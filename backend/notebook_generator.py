"""Gemini-powered notebook generation pipeline — multi-provider edition."""
from __future__ import annotations

import json
import io
import time
from typing import Callable, Optional

import nbformat
from nbformat.v4 import new_notebook, new_code_cell, new_markdown_cell

from providers import call_llm_with_retry, PROVIDERS

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
DEFAULT_MODEL = "gemini-2.5-pro"
DEFAULT_PROVIDER = "gemini"

MAX_TOKENS_ANALYSIS = 8192
MAX_TOKENS_DESIGN = 8192
MAX_TOKENS_GENERATE = 100000
MAX_TOKENS_VALIDATE = 100000

# Cell-count thresholds to detect truncation
MIN_CELLS_CPU = 10     # 12 sections => at least 10 cells expected
MIN_CELLS_GPU = 16     # 14 sections => at least 16 cells expected
MAX_GENERATE_RETRIES = 2  # Extra retries on truncation

ProgressCallback = Callable[[int, str, str, Optional[dict]], None]
ThinkingCallback = Callable[[str], None]

# ---------------------------------------------------------------------------
# Framework / Difficulty helpers
# ---------------------------------------------------------------------------
FRAMEWORK_INSTRUCTIONS = {
    "pytorch": "Use **PyTorch** (torch.nn.Module, torch.optim, DataLoader) for all model code.",
    "tensorflow": "Use **TensorFlow / Keras** (tf.keras.Model, tf.keras.layers, tf.data) for all model code.",
    "jax": "Use **JAX + Flax** (flax.linen, optax) for all model code.",
}

DIFFICULTY_INSTRUCTIONS = {
    "beginner": (
        "Target audience: absolute beginners. "
        "Explain every concept in plain English, add extensive markdown commentary, "
        "keep code blocks short with inline comments on every non-trivial line. "
        "Avoid advanced patterns."
    ),
    "intermediate": (
        "Target audience: intermediate ML practitioners. "
        "Provide clear explanations but assume familiarity with basic concepts. "
        "Balance depth and readability."
    ),
    "advanced": (
        "Target audience: experienced researchers. "
        "Focus on implementation fidelity and technical depth. "
        "Minimise hand-holding; use concise explanations and focus on non-obvious details."
    ),
}

COMPUTE_MODE_INSTRUCTIONS = {
    "cpu": (
        "You use real ML components at a REDUCED / TOY scale that runs on CPU. "
        "Use small dimensions (embed_dim=64, num_layers=2, etc.), synthetic data, "
        "and short training runs so the notebook executes in under 2 minutes on a laptop CPU."
    ),
    "gpu": (
        "You replicate the paper's ORIGINAL architecture at FULL SCALE with the exact "
        "hyperparameters, dimensions, and layer counts described in the paper. "
        "Use the real dataset or a realistic substitute. "
        "The notebook is intended to run on a GPU (e.g., Colab GPU, cloud instance). "
        "Include CUDA device setup, mixed-precision training if applicable, "
        "and proper GPU memory management. Do NOT reduce dimensions or simplify the architecture."
    ),
}

# ---------------------------------------------------------------------------
# Prompts
# ---------------------------------------------------------------------------
SYSTEM_PROMPT_TEMPLATE = (
    "You are an expert research engineer and educator who faithfully implements "
    "academic papers as runnable, educational Python code. {framework_instruction} "
    "{compute_mode_instruction} "
    "You prioritize faithful replication of the paper's architecture "
    "and algorithms while making the code deeply educational with clear explanations, "
    "verbose logging, and insightful visualizations. "
    "{difficulty_instruction}"
)

ANALYSIS_PROMPT = """\
Read this research paper carefully and extract a thorough structured analysis.

Return a JSON object with EXACTLY these fields:

{
  "title": "Full paper title",
  "authors": "Author list as a single string",
  "abstract_summary": "2-3 sentence plain English summary of the paper",
  "problem_statement": "What problem does the paper solve? (2-3 sentences, no jargon)",
  "key_insight": "The core idea or innovation in one sentence",
  "algorithms": [
    {
      "name": "Algorithm name",
      "description": "What this algorithm does in plain English",
      "inputs": ["list of inputs with types and shapes"],
      "outputs": ["list of outputs with types and shapes"],
      "steps": ["ordered list of DETAILED algorithmic steps"],
      "is_core": true,
      "equations": ["key equations in LaTeX"],
      "architecture_details": "Neural network architecture description"
    }
  ],
  "baselines": [
    {
      "name": "Baseline method name",
      "description": "Detailed description including loss function and training procedure"
    }
  ],
  "evaluation_metrics": ["list of metrics with formulas if available"],
  "key_equations": ["ALL important equations from the paper"],
  "model_architecture": {
    "type": "Transformer/CNN/RNN/etc.",
    "key_layers": ["list of layer types"],
    "dimensions": "hidden dim, num heads, num layers",
    "special_features": "non-standard architectural choices"
  },
  "dataset": {
    "name": "Dataset name",
    "description": "Brief description",
    "preprocessing": "Special preprocessing steps"
  },
  "research_field": "Primary field in 2-4 words",
  "key_contributions": ["Contribution in 4-7 words each"]
}

Be exhaustive. Extract every algorithmic detail, equation, and architectural choice.
"""

DESIGN_PROMPT_TEMPLATE = """\
You are given the analysis of a research paper (below). Design a **toy implementation plan** \
for a Jupyter notebook that demonstrates the paper's core ideas using real {framework_name} code \
at a small, CPU-runnable scale.

**Paper Analysis:**
```json
{analysis_json}
```

Return a JSON object with:

{{
  "notebook_title": "A clear, descriptive title",
  "model_architecture": {{
    "type": "Transformer/CNN/RNN/etc.",
    "embed_dim": 64,
    "num_layers": 2,
    "num_heads": 4,
    "vocab_size": 1000,
    "max_seq_len": 32,
    "other_params": {{}}
  }},
  "synthetic_data": {{
    "description": "What kind of synthetic/toy data to generate",
    "size": "e.g., 500 training samples, 100 test samples",
    "generation_method": "How to create it"
  }},
  "training_config": {{
    "num_epochs": 10,
    "batch_size": 16,
    "learning_rate": 0.001,
    "optimizer": "Adam",
    "loss_function": "CrossEntropyLoss or custom"
  }},
  "mock_models": [
    {{
      "name": "BaselineModel",
      "purpose": "What baseline this represents",
      "architecture_summary": "Brief description"
    }},
    {{
      "name": "PaperModel",
      "purpose": "The paper's proposed method",
      "architecture_summary": "Brief description"
    }}
  ],
  "visualizations": [
    {{
      "type": "training curves",
      "description": "Loss over time for both models"
    }},
    {{
      "type": "metric comparison",
      "description": "Bar chart comparing baseline vs paper method"
    }}
  ],
  "implementation_notes": "Important considerations or simplifications"
}}

Make it realistic but small-scale. Focus on educational clarity.
"""

DESIGN_PROMPT_GPU_TEMPLATE = """\
You are given the analysis of a research paper (below). Design a **full-scale implementation plan** \
for a Jupyter notebook that replicates the paper's architecture using real {framework_name} code \
with the ORIGINAL hyperparameters and dimensions from the paper.

**Paper Analysis:**
```json
{analysis_json}
```

Return a JSON object with:

{{
  "notebook_title": "A clear, descriptive title",
  "model_architecture": {{
    "type": "Transformer/CNN/RNN/etc.",
    "embed_dim": "USE THE PAPER'S ORIGINAL VALUE (e.g., 512, 768, 1024)",
    "num_layers": "USE THE PAPER'S ORIGINAL VALUE (e.g., 6, 12, 24)",
    "num_heads": "USE THE PAPER'S ORIGINAL VALUE (e.g., 8, 12, 16)",
    "vocab_size": "USE THE PAPER'S ORIGINAL VALUE or a standard tokenizer size",
    "max_seq_len": "USE THE PAPER'S ORIGINAL VALUE",
    "other_params": {{}}
  }},
  "dataset": {{
    "description": "The real dataset from the paper or a realistic substitute",
    "size": "Full training size or a practical large subset",
    "download_method": "How to download/load the dataset (e.g., torchvision, HuggingFace datasets)"
  }},
  "training_config": {{
    "num_epochs": "USE THE PAPER'S ORIGINAL VALUE",
    "batch_size": "USE THE PAPER'S ORIGINAL VALUE",
    "learning_rate": "USE THE PAPER'S ORIGINAL VALUE",
    "optimizer": "USE THE PAPER'S ORIGINAL OPTIMIZER with exact settings",
    "loss_function": "USE THE PAPER'S ORIGINAL LOSS",
    "scheduler": "Learning rate scheduler from the paper",
    "mixed_precision": true
  }},
  "gpu_setup": {{
    "device": "cuda",
    "mixed_precision": true,
    "gradient_accumulation_steps": 1,
    "memory_optimization": "Gradient checkpointing / other techniques if needed"
  }},
  "models": [
    {{
      "name": "PaperModel",
      "purpose": "The paper's proposed method — FULL SCALE",
      "architecture_summary": "Complete description with original dimensions"
    }}
  ],
  "visualizations": [
    {{
      "type": "training curves",
      "description": "Loss and metrics over time"
    }},
    {{
      "type": "metric comparison",
      "description": "Comparison chart"
    }}
  ],
  "implementation_notes": "Important considerations for full-scale training"
}}

Use the EXACT hyperparameters from the paper. Do NOT reduce any dimensions.
"""

GENERATE_PROMPT_TEMPLATE = """\
You have analyzed a research paper and designed a toy implementation plan. \
Now generate the **complete Jupyter notebook** as a list of cells.

**Paper Analysis:**
```json
{analysis_json}
```

**Design Plan:**
```json
{design_json}
```

Return a JSON array of notebook cells following this **exact 12-section structure**:

1. **Title & Paper Overview** (markdown) — Paper title, authors, one-paragraph summary
2. **Problem Intuition** (markdown) — Explain the problem in simple terms with an analogy
3. **Imports & Setup** (code) — All imports, set random seeds, device setup
4. **Dataset & Tokenization** (code + markdown) — Generate synthetic data, show samples
5. **Model Architecture** (code + markdown) — Define the {framework_name} model class(es)
6. **Loss Function & Training Utilities** (code) — Loss function, training loop helper
7. **Baseline Implementation** (code + markdown) — Simple baseline model
8. **Paper's Main Algorithm — Training** (code + markdown) — Implement paper's method
9. **Inference / Generation** (code + markdown) — Run inference, show predictions
10. **Full Experiment & Evaluation** (code) — Train both models, compute metrics
11. **Visualizations** (code) — Plot training curves, comparison charts
12. **Summary & Next Steps** (markdown) — What we learned, ideas for extension

Each cell must be:
```json
{{
  "cell_type": "code" | "markdown",
  "source": "the full cell content as a string"
}}
```

**CRITICAL REQUIREMENTS:**
- Use REAL {framework_name} components (actual model classes, optimizers, training loops)
- NO placeholders like "# TODO" or "pass" — write complete working code
- Include plenty of print statements for educational insight
- Add comments explaining key lines
- Make it runnable on CPU with small data
- Follow the 12-section structure exactly
- **DEEP MARKDOWN EXPLANATIONS**: Before EVERY code cell, include a markdown cell that:
  1. Explains WHAT the following code does in plain English
  2. Explains WHY this step is necessary in the context of the paper
  3. Explains HOW the code connects to the paper's algorithms/equations
  4. Highlights any simplifications made for the toy implementation
  5. Notes any important mathematical concepts or formulas being implemented
- Each markdown explanation should be 3-8 sentences minimum, not just a one-line header
- Use LaTeX equations in markdown cells where relevant (e.g., $L = -\\sum y \\log(\\hat{{y}})$)

Return ONLY the JSON array of cells, no extra text.
"""

GENERATE_PROMPT_GPU_TEMPLATE = """\
You have analyzed a research paper and designed a full-scale implementation plan. \
Now generate the **complete Jupyter notebook** as a list of cells.

**Paper Analysis:**
```json
{analysis_json}
```

**Design Plan:**
```json
{design_json}
```

Return a JSON array of notebook cells following this **exact 14-section structure**:

1. **Title & Paper Overview** (markdown) — Paper title, authors, one-paragraph summary
2. **Problem Intuition** (markdown) — Explain the problem in simple terms
3. **GPU Setup & Imports** (code) — All imports, CUDA device setup, mixed-precision setup
4. **Dataset Loading** (code + markdown) — Load the real/realistic dataset
5. **Data Preprocessing & Tokenization** (code + markdown) — Full preprocessing pipeline
6. **Model Architecture** (code + markdown) — Define the {framework_name} model with ORIGINAL dimensions
7. **Loss Function & Training Utilities** (code) — Loss function, scheduler, gradient clipping
8. **Training Loop** (code + markdown) — Full training loop with mixed-precision, gradient accumulation
9. **Baseline Implementation** (code + markdown) — Baseline for comparison if applicable
10. **Full Training Run** (code) — Train the model for the full number of epochs
11. **Inference / Generation** (code + markdown) — Run inference, show predictions
12. **Evaluation** (code) — Compute paper's metrics
13. **Visualizations** (code) — Plot training curves, comparison charts
14. **Summary & Next Steps** (markdown) — What we achieved, reproduction results

Each cell must be:
```json
{{
  "cell_type": "code" | "markdown",
  "source": "the full cell content as a string"
}}
```

**CRITICAL REQUIREMENTS:**
- Use REAL {framework_name} components with ORIGINAL paper dimensions
- Include CUDA device placement (model.to(device), data.to(device))
- Use torch.cuda.amp / mixed precision where beneficial
- NO placeholders like "# TODO" or "pass" — write complete working code
- Include proper GPU memory management (torch.cuda.empty_cache() if needed)
- The notebook must be runnable on a GPU (Colab T4/V100/A100)
- Use the paper's exact hyperparameters for training config
- **DEEP MARKDOWN EXPLANATIONS**: Before EVERY code cell, include a markdown cell explaining:
  1. WHAT the code does
  2. WHY this step follows the paper's method
  3. HOW it connects to the paper's equations
  4. Notes on GPU/memory considerations
- Use LaTeX equations in markdown cells where relevant

Return ONLY the JSON array of cells, no extra text.
"""

VALIDATE_PROMPT_TEMPLATE = """\
You are given a list of Jupyter notebook cells (indexed from 0). Validate them.

**Cells:**
```json
{cells_json}
```

Check for:
1. **Undefined variables** — every variable must be defined before use
2. **Missing imports** — all libraries must be imported
3. **Syntax errors** — valid Python syntax
4. **Logical flow** — cells execute in order without errors
5. **No placeholders** — no "# TODO", "pass", or "..." in critical code
6. **Complete implementations** — all functions fully implemented

**IMPORTANT**: Do NOT return all cells. Return ONLY a JSON array of **patches** for
cells that need fixing. Each patch has the cell index and corrected source:

```json
[
  {{
    "cell_index": 2,
    "corrected_source": "import torch\\nimport math\\n..."
  }}
]
```

If ALL cells are already correct, return an empty array: `[]`

Return ONLY the JSON array of patches, no extra text.
"""


# ---------------------------------------------------------------------------
# JSON parser with LLM repair
# ---------------------------------------------------------------------------
def _parse_json(
    raw: str,
    step: str,
    provider: str,
    model: str,
    api_key: str,
) -> dict | list:
    text = raw.strip()
    if text.startswith("```"):
        text = text.split("\n", 1)[1]
    if text.endswith("```"):
        text = text[:-3]
    text = text.strip()

    try:
        return json.loads(text)
    except json.JSONDecodeError as e:
        repair_prompt = (
            f"The following text was supposed to be valid JSON but has a syntax error:\n\n"
            f"{text[:4000]}\n\nError: {e}\n\nReturn ONLY the corrected valid JSON."
        )
        repaired = call_llm_with_retry(
            provider, model, api_key,
            "You are a JSON repair tool. Return only valid JSON.",
            [repair_prompt],
            max_tokens=max(len(text) // 2, 4096),
        )
        repaired = repaired.strip()
        if repaired.startswith("```"):
            repaired = repaired.split("\n", 1)[1]
        if repaired.endswith("```"):
            repaired = repaired[:-3]
        return json.loads(repaired.strip())


# ---------------------------------------------------------------------------
# Notebook Builder
# ---------------------------------------------------------------------------
def _build_notebook(cells_json: list) -> nbformat.NotebookNode:
    nb = new_notebook()
    nb.metadata.kernelspec = {"display_name": "Python 3", "language": "python", "name": "python3"}
    nb.metadata.language_info = {"name": "python", "version": "3.9"}

    for cell in cells_json:
        if cell["cell_type"] == "markdown":
            nb.cells.append(new_markdown_cell(cell["source"]))
        elif cell["cell_type"] == "code":
            nb.cells.append(new_code_cell(cell["source"]))
    return nb


def _nb_to_bytes(nb: nbformat.NotebookNode) -> bytes:
    buf = io.StringIO()
    nbformat.write(nb, buf)
    return buf.getvalue().encode("utf-8")


def _cells_to_bytes(cells: list) -> bytes:
    return _nb_to_bytes(_build_notebook(cells))


# ---------------------------------------------------------------------------
# Main Pipeline
# ---------------------------------------------------------------------------
def run_pipeline(
    pdf_bytes: bytes,
    model: str = DEFAULT_MODEL,
    on_progress: ProgressCallback | None = None,
    api_key: str = "",
    on_thinking: ThinkingCallback | None = None,
    provider: str = DEFAULT_PROVIDER,
    framework: str = "pytorch",
    difficulty: str = "intermediate",
    compute_mode: str = "cpu",
) -> tuple[bytes, bytes | None]:
    """Run the full pipeline. Returns (final_notebook_bytes, draft_notebook_bytes)."""
    import re as _re

    def _notify(step: int, name: str, detail: str = "", extra: dict | None = None):
        if on_progress:
            on_progress(step, name, detail, extra)

    # Build system prompt with framework, difficulty, & compute mode
    fw_instruction = FRAMEWORK_INSTRUCTIONS.get(framework.lower(), FRAMEWORK_INSTRUCTIONS["pytorch"])
    diff_instruction = DIFFICULTY_INSTRUCTIONS.get(difficulty.lower(), DIFFICULTY_INSTRUCTIONS["intermediate"])
    cm_instruction = COMPUTE_MODE_INSTRUCTIONS.get(compute_mode.lower(), COMPUTE_MODE_INSTRUCTIONS["cpu"])
    system_prompt = SYSTEM_PROMPT_TEMPLATE.format(
        framework_instruction=fw_instruction,
        difficulty_instruction=diff_instruction,
        compute_mode_instruction=cm_instruction,
    )

    is_gpu = compute_mode.lower() == "gpu"

    framework_name = {"pytorch": "PyTorch", "tensorflow": "TensorFlow/Keras", "jax": "JAX/Flax"}.get(
        framework.lower(), "PyTorch"
    )

    draft_bytes = None

    # Step 1: Analyze
    _notify(1, "Analyzing paper", "Reading PDF and extracting structure...")
    analysis_raw = call_llm_with_retry(
        provider, model, api_key, system_prompt,
        [ANALYSIS_PROMPT], pdf_bytes, MAX_TOKENS_ANALYSIS, on_thinking,
    )
    analysis = _parse_json(analysis_raw, "analysis", provider, model, api_key)
    title = analysis.get("title", "Unknown Paper")

    raw_metrics = analysis.get("evaluation_metrics", [])
    clean_metrics = [_re.split(r"\s*[=(]", m)[0].strip().rstrip(",") for m in raw_metrics[:4] if m]

    _notify(1, "Analyzing paper", f"Found: {title}", {
        "type": "analysis",
        "title": title,
        "algorithms": len(analysis.get("algorithms", [])),
        "algorithm_names": [a.get("name", "") for a in analysis.get("algorithms", [])[:4]],
        "insight": analysis.get("key_insight", ""),
        "problem": analysis.get("problem_statement", ""),
        "abstract_summary": analysis.get("abstract_summary", ""),
        "model_type": analysis.get("model_architecture", {}).get("type", ""),
        "authors": analysis.get("authors", ""),
        "research_field": analysis.get("research_field", ""),
        "key_contributions": analysis.get("key_contributions", [])[:3],
        "metrics": clean_metrics,
        "dataset_name": analysis.get("dataset", {}).get("name", ""),
        "key_layers": analysis.get("model_architecture", {}).get("key_layers", [])[:4],
        "baseline_names": [b.get("name", "") for b in analysis.get("baselines", [])[:3]],
    })

    # Step 2: Design
    _notify(2, "Designing implementation", f"Planning {'full-scale' if is_gpu else 'toy'} architecture...")
    design_template = DESIGN_PROMPT_GPU_TEMPLATE if is_gpu else DESIGN_PROMPT_TEMPLATE
    design_prompt = design_template.format(
        analysis_json=json.dumps(analysis, indent=2),
        framework_name=framework_name,
    )
    design_raw = call_llm_with_retry(
        provider, model, api_key, system_prompt,
        [design_prompt], pdf_bytes, MAX_TOKENS_DESIGN, on_thinking,
    )
    design = _parse_json(design_raw, "design", provider, model, api_key)
    arch = design.get("model_architecture", {})
    _notify(2, "Designing implementation", "Architecture designed", {
        "type": "design",
        "notebook_title": design.get("notebook_title", ""),
        "model_type": arch.get("type", ""),
        "embed_dim": arch.get("embed_dim", ""),
        "num_layers": arch.get("num_layers", ""),
        "num_heads": arch.get("num_heads", ""),
    })

    # Step 3: Generate (with retry on truncation)
    _notify(3, "Generating notebook", f"Writing {'full-scale' if is_gpu else 'toy'} {framework_name} code...")
    gen_template = GENERATE_PROMPT_GPU_TEMPLATE if is_gpu else GENERATE_PROMPT_TEMPLATE
    gen_prompt = gen_template.format(
        analysis_json=json.dumps(analysis, indent=2),
        design_json=json.dumps(design, indent=2),
        framework_name=framework_name,
    )

    min_cells = MIN_CELLS_GPU if is_gpu else MIN_CELLS_CPU
    cells = []

    for attempt in range(1 + MAX_GENERATE_RETRIES):
        prompts_to_send = [gen_prompt]
        if attempt > 0:
            # On retry, add a strong completeness instruction
            prompts_to_send.append(
                f"\n\n**CRITICAL**: Your previous attempt was TRUNCATED and only produced "
                f"{len(cells)} cells. A complete notebook MUST have at least {min_cells} cells "
                f"covering ALL {'14' if is_gpu else '12'} sections. "
                f"You MUST generate every single section. Do NOT stop early. "
                f"Return the COMPLETE JSON array of ALL cells."
            )
            _notify(3, "Generating notebook",
                    f"Retrying (attempt {attempt + 1}) — previous had only {len(cells)} cells...")

        cells_raw = call_llm_with_retry(
            provider, model, api_key, system_prompt,
            prompts_to_send, pdf_bytes, MAX_TOKENS_GENERATE, on_thinking,
        )
        cells = _parse_json(cells_raw, "generate", provider, model, api_key)

        if not isinstance(cells, list):
            cells = []
            continue

        if len(cells) >= min_cells:
            break  # Good enough — exit retry loop
        # else: too few cells, loop will retry

    code_cells = sum(1 for c in cells if c.get("cell_type") == "code")

    draft_bytes = _cells_to_bytes(cells)
    _notify(3, "Generating notebook", f"Generated {len(cells)} cells ({code_cells} code)", {
        "type": "cells_generated",
        "num_cells": len(cells),
        "code_cells": code_cells,
    })

    # Step 4: Validate (patch-based — never re-emits all cells)
    _notify(4, "Validating code", "LLM reviewing for errors...")
    validated_cells = list(cells)  # Start with the draft cells

    try:
        validate_prompt = VALIDATE_PROMPT_TEMPLATE.format(cells_json=json.dumps(cells, indent=2))
        validated_raw = call_llm_with_retry(
            provider, model, api_key, system_prompt,
            [validate_prompt], None, MAX_TOKENS_VALIDATE, on_thinking,
        )
        patches = _parse_json(validated_raw, "validate", provider, model, api_key)

        # Apply patches if we got a list of patch objects
        if isinstance(patches, list):
            applied = 0
            for patch in patches:
                if not isinstance(patch, dict):
                    continue
                idx = patch.get("cell_index")
                corrected = patch.get("corrected_source")
                if idx is not None and corrected is not None and 0 <= idx < len(validated_cells):
                    validated_cells[idx]["source"] = corrected
                    applied += 1
            _notify(4, "Validating code",
                    f"Validation complete — applied {applied} fix{'es' if applied != 1 else ''}")
        else:
            _notify(4, "Validating code", "Validation complete — no changes needed")
    except Exception:
        # If validation fails entirely, fall back to draft cells
        _notify(4, "Validating code", "Validation complete (used draft)")

    final_bytes = _nb_to_bytes(_build_notebook(validated_cells))
    return final_bytes, draft_bytes