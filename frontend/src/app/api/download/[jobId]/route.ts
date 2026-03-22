import { NextRequest, NextResponse } from "next/server"

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000"

export async function GET(
  request: NextRequest,
  { params }: { params: { jobId: string } }
) {
  const jobId = params.jobId
  const title = request.nextUrl.searchParams.get("title") || "generated_notebook"

  // Sanitize title for filename
  const safeTitle = title.replace(/[^a-zA-Z0-9 _\-.,()]/g, "").trim() || "generated_notebook"
  const filename = `${safeTitle}.ipynb`

  try {
    // Fetch the notebook from the backend
    const resp = await fetch(`${API_URL}/api/download/${jobId}`, {
      cache: "no-store",
    })

    if (!resp.ok) {
      return NextResponse.json({ error: "Notebook not found" }, { status: 404 })
    }

    const blob = await resp.blob()
    const buffer = Buffer.from(await blob.arrayBuffer())

    // Return as a same-origin download with proper headers
    return new NextResponse(buffer, {
      status: 200,
      headers: {
        "Content-Type": "application/octet-stream",
        "Content-Disposition": `attachment; filename="${filename}"`,
        "Content-Length": buffer.length.toString(),
      },
    })
  } catch (err) {
    return NextResponse.json({ error: "Download failed" }, { status: 502 })
  }
}
