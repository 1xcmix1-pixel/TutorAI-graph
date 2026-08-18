from __future__ import annotations
import os

import traceback
import uuid
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.staticfiles import StaticFiles

from .core import DEFAULT_MODEL_NAME, get_graph

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

# Permanent location where generated files will be stored.
#
# STORAGE_ROOT = Path(
#     r"F:\shit\some files of work\testing module"
# )

STORAGE_ROOT = Path(
    os.getenv(
        "GRAPH_STORAGE_PATH",
        "storage",
    )
)

STORAGE_ROOT.mkdir(
    parents=True,
    exist_ok=True,
)


# ---------------------------------------------------------------------------
# FastAPI application
# ---------------------------------------------------------------------------

app = FastAPI(
    title="Semantica Graph API",
    description="Generate knowledge graphs from PDF documents.",
    version="0.1.0",
)


# ---------------------------------------------------------------------------
# Static file serving
# ---------------------------------------------------------------------------
#
# Anything stored inside STORAGE_ROOT can now be accessed through:
#
#     http://127.0.0.1:8000/files/<filename>
#
# We use a mounted directory rather than manually creating a download
# endpoint for every file type.
#
app.mount(
    "/files",
    StaticFiles(directory=str(STORAGE_ROOT)),
    name="files",
)


# ---------------------------------------------------------------------------
# Basic endpoints
# ---------------------------------------------------------------------------

@app.get("/")
def root():
    return {
        "service": "semantica-graph",
        "status": "running",
    }


@app.get("/health")
def health():
    return {
        "status": "healthy",
    }


# ---------------------------------------------------------------------------
# Graph generation endpoint
# ---------------------------------------------------------------------------

@app.post("/generate-graph")
async def generate_graph(
    pdf: UploadFile = File(...),
    model: str = Form(DEFAULT_MODEL_NAME),
):
    # -----------------------------------------------------------------------
    # Validate uploaded file
    # -----------------------------------------------------------------------

    if not pdf.filename:
        raise HTTPException(
            status_code=400,
            detail="No PDF filename was provided.",
        )

    if not pdf.filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=400,
            detail="The uploaded file must be a PDF.",
        )

    try:
        # -------------------------------------------------------------------
        # Create a unique directory for this graph-generation request.
        #
        # Example:
        #
        # F:\shit\some files of work\testing module\
        #     9f5e1c6e5a1b4c9b8e6e3c2a1d0f1234\
        #         deepseek_deepseek_v4_flash_0731_x_graph.json
        #         deepseek_deepseek_v4_flash_0731_x_graph.html
        #         deepseek_deepseek_v4_flash_0731_x_tree.html
        #         deepseek_deepseek_v4_flash_0731_x_llm_response.txt
        #
        # The UUID prevents two simultaneous requests from overwriting
        # each other's output.
        # -------------------------------------------------------------------

        request_id = uuid.uuid4().hex

        request_output_dir = STORAGE_ROOT / request_id

        request_output_dir.mkdir(
            parents=True,
            exist_ok=True,
        )

        # -------------------------------------------------------------------
        # Create temporary location for the uploaded PDF.
        #
        # The PDF itself does not need to remain permanently stored.
        # The four generated files do.
        # -------------------------------------------------------------------

        import tempfile

        with tempfile.TemporaryDirectory() as temp_dir:

            temp_dir_path = Path(temp_dir)

            # ----------------------------------------------------------------
            # Sanitize the uploaded filename.
            #
            # We only use the filename as the temporary PDF name.
            # ----------------------------------------------------------------

            pdf_filename = Path(pdf.filename).name

            pdf_path = temp_dir_path / pdf_filename

            # ----------------------------------------------------------------
            # Read uploaded PDF
            # ----------------------------------------------------------------

            contents = await pdf.read()

            if not contents:
                raise HTTPException(
                    status_code=400,
                    detail="The uploaded PDF is empty.",
                )

            pdf_path.write_bytes(contents)

            # ----------------------------------------------------------------
            # Run your existing graph-generation pipeline.
            #
            # IMPORTANT:
            #
            # We now pass request_output_dir instead of a temporary output
            # directory.
            #
            # Therefore get_graph() writes its four files permanently to:
            #
            # F:\shit\some files of work\testing module\<request_id>\
            # ----------------------------------------------------------------

            graph = get_graph(
                model_name=model,
                input_pdf_file_location=str(pdf_path),
                output_save_location=str(request_output_dir),
            )

        # -------------------------------------------------------------------
        # Find the files produced by get_graph().
        # -------------------------------------------------------------------

        json_files = list(
            request_output_dir.glob("*_graph.json")
        )

        graph_html_files = list(
            request_output_dir.glob("*_graph.html")
        )

        tree_html_files = list(
            request_output_dir.glob("*_tree.html")
        )

        raw_response_files = list(
            request_output_dir.glob("*_llm_response.txt")
        )

        # -------------------------------------------------------------------
        # Make sure the expected files actually exist.
        # -------------------------------------------------------------------

        if not json_files:
            raise RuntimeError(
                "Graph generation completed, but the graph JSON file "
                "was not found."
            )

        if not graph_html_files:
            raise RuntimeError(
                "Graph generation completed, but the graph HTML file "
                "was not found."
            )

        if not tree_html_files:
            raise RuntimeError(
                "Graph generation completed, but the tree HTML file "
                "was not found."
            )

        if not raw_response_files:
            raise RuntimeError(
                "Graph generation completed, but the raw LLM response "
                "file was not found."
            )

        # -------------------------------------------------------------------
        # There should normally be exactly one of each.
        #
        # Take the first one in case the implementation later changes to
        # produce more files.
        # -------------------------------------------------------------------

        json_file = json_files[0]
        graph_html_file = graph_html_files[0]
        tree_html_file = tree_html_files[0]
        raw_response_file = raw_response_files[0]

        # -------------------------------------------------------------------
        # Build URLs.
        #
        # request_id is used as a directory component, so the URL becomes:
        #
        # /files/<request_id>/<filename>
        #
        # request.base_url gives us:
        #
        # http://127.0.0.1:8000/
        #
        # locally, and later something like:
        #
        # https://your-service.onrender.com/
        #
        # when deployed.
        # -------------------------------------------------------------------

        # We don't need Request just to construct these URLs if we return
        # relative URLs. Relative URLs are actually better for your Flutter
        # client because the server hostname can change.
        json_url = (
            f"/files/{request_id}/{json_file.name}"
        )

        graph_html_url = (
            f"/files/{request_id}/{graph_html_file.name}"
        )

        tree_html_url = (
            f"/files/{request_id}/{tree_html_file.name}"
        )

        raw_response_url = (
            f"/files/{request_id}/{raw_response_file.name}"
        )

        # -------------------------------------------------------------------
        # Return both:
        #
        # 1. The actual graph dictionary
        # 2. URLs to all generated files
        # -------------------------------------------------------------------

        return {
            "success": True,

            "request_id": request_id,

            "graph": graph,

            "files": {
                "graph_json": {
                    "filename": json_file.name,
                    "url": json_url,
                },

                "graph_html": {
                    "filename": graph_html_file.name,
                    "url": graph_html_url,
                },

                "tree_html": {
                    "filename": tree_html_file.name,
                    "url": tree_html_url,
                },

                "llm_response": {
                    "filename": raw_response_file.name,
                    "url": raw_response_url,
                },
            },
        }

    except HTTPException:
        # Let our intentional HTTP errors pass through unchanged.
        raise

    except Exception as exc:
        traceback.print_exc()

        raise HTTPException(
            status_code=500,
            detail=str(exc),
        ) from exc