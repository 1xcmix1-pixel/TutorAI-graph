# this read me is for the API use
Yes. If by the **4 files** you mean the four files your current `get_graph()` produces:

1. `*_graph.json`
2. `*_graph.html`
3. `*_tree.html`
4. `*_llm_response.txt`

then I recommend **storing them permanently and returning URLs for all four files**, rather than trying to put four independent files directly into one HTTP response.

The API response can contain:

* the parsed `graph` dictionary;
* the names of all four generated files;
* URLs that the client can use to download/open each file.

This is also much easier for your eventual Flutter client.

## 1. Replace your `api.py` with this

```python
from __future__ import annotations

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
# Windows path:
# F:\shit\some files of work\testing module
#
# Using a raw string is important because Windows paths contain backslashes.
STORAGE_ROOT = Path(
    r"F:\shit\some files of work\testing module"
)


# Make sure the storage directory exists when the API starts.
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
```

---

# 2. What this changes

Previously you had:

```python
with tempfile.TemporaryDirectory() as temp_dir:
```

and then:

```python
output_dir = temp_dir_path / "output"
```

That was the fundamental problem.

Your files were being generated somewhere like:

```text
C:\Users\...\AppData\Local\Temp\tmpabc123\output\
```

and then deleted when this finished:

```python
with tempfile.TemporaryDirectory():
```

Now the temporary directory is used **only for the uploaded PDF**.

The generated files go here:

```text
F:\shit\some files of work\testing module\<request_id>\
```

For example:

```text
F:\shit\some files of work\testing module\
│
├── 2d8c6c6f3b2f4f8c9c3d9e8a7b6c5d4e\
│   ├── deepseek_deepseek_v4_flash_0731_mybook_graph.json
│   ├── deepseek_deepseek_v4_flash_0731_mybook_graph.html
│   ├── deepseek_deepseek_v4_flash_0731_mybook_tree.html
│   └── deepseek_deepseek_v4_flash_0731_mybook_llm_response.txt
│
├── 6a1b2c3d4e5f67890123456789abcdef\
│   ├── deepseek_deepseek_v4_flash_0731_math_graph.json
│   ├── deepseek_deepseek_v4_flash_0731_math_graph.html
│   ├── deepseek_deepseek_v4_flash_0731_math_tree.html
│   └── deepseek_deepseek_v4_flash_0731_math_llm_response.txt
```

This is preferable to putting everything directly in:

```text
F:\shit\some files of work\testing module\
```

because two requests could otherwise produce the same filename.

---

# 3. Your `get_graph()` does not need to change

This is important.

Your existing:

```python
get_graph(
    model_name=model,
    input_pdf_file_location=str(pdf_path),
    output_save_location=str(request_output_dir),
)
```

already accepts an output directory.

And your `core.py` creates:

```python
json_path = output_dir / f"{base_name}_graph.json"
html_path = output_dir / f"{base_name}_graph.html"
tree_html_path = output_dir / f"{base_name}_tree.html"
raw_response_path = output_dir / f"{base_name}_llm_response.txt"
```

So we simply give it a **permanent output directory**.

The architecture becomes:

```text
                    Flutter / Browser
                           │
                           │ POST PDF
                           ▼
                  ┌──────────────────┐
                  │   FastAPI API    │
                  │     api.py       │
                  └────────┬─────────┘
                           │
                           ▼
                    temporary PDF
                           │
                           ▼
                    get_graph()
                           │
             ┌─────────────┼─────────────┐
             │             │             │
             ▼             ▼             ▼
          PyMuPDF       OpenRouter    Semantica
             │             │             │
             └─────────────┼─────────────┘
                           │
                           ▼
              permanent output directory
                           │
          ┌────────────────┼────────────────┐
          │                │                │
          ▼                ▼                ▼
       JSON             Graph HTML       Tree HTML
          │
          ▼
     Raw LLM response
```

---

# 4. What the API returns

Suppose you POST a PDF.

The response will look approximately like:

```json
{
  "success": true,
  "request_id": "2d8c6c6f3b2f4f8c9c3d9e8a7b6c5d4e",
  "graph": {
    "entities": [
      {
        "id": "functions",
        "text": "Functions",
        "type": "ScientificConcept"
      }
    ],
    "relationships": []
  },
  "files": {
    "graph_json": {
      "filename": "deepseek_deepseek_v4_flash_0731_math_graph.json",
      "url": "/files/2d8c6c6f3b2f4f8c9c3d9e8a7b6c5d4e/deepseek_deepseek_v4_flash_0731_math_graph.json"
    },
    "graph_html": {
      "filename": "deepseek_deepseek_v4_flash_0731_math_graph.html",
      "url": "/files/2d8c6c6f3b2f4f8c9c3d9e8a7b6c5d4e/deepseek_deepseek_v4_flash_0731_math_graph.html"
    },
    "tree_html": {
      "filename": "deepseek_deepseek_v4_flash_0731_math_tree.html",
      "url": "/files/2d8c6c6f3b2f4f8c9c3d9e8a7b6c5d4e/deepseek_deepseek_v4_flash_0731_math_tree.html"
    },
    "llm_response": {
      "filename": "deepseek_deepseek_v4_flash_0731_math_llm_response.txt",
      "url": "/files/2d8c6c6f3b2f4f8c9c3d9e8a7b6c5d4e/deepseek_deepseek_v4_flash_0731_math_llm_response.txt"
    }
  }
}
```

The important part is that the `graph` remains directly available to your application.

---

# 5. The files are now accessible through HTTP

Because we added:

```python
app.mount(
    "/files",
    StaticFiles(directory=str(STORAGE_ROOT)),
    name="files",
)
```

this:

```text
/files/2d8c6c6f3b2f4f8c9c3d9e8a7b6c5d4e/math_tree.html
```

maps to:

```text
F:\shit\some files of work\testing module\
    2d8c6c6f3b2f4f8c9c3d9e8a7b6c5d4e\
        math_tree.html
```

So locally you can open something like:

```text
http://127.0.0.1:8000/files/2d8c6c6f3b2f4f8c9c3d9e8a7b6c5d4e/deepseek_deepseek_v4_flash_0731_math_tree.html
```

in your browser.

The graph HTML similarly:

```text
http://127.0.0.1:8000/files/<request_id>/<graph_file>.html
```

and the JSON:

```text
http://127.0.0.1:8000/files/<request_id>/<graph_file>.json
```

---

# 6. There is one important limitation if you later deploy this to Render

This part matters given your earlier question about Render.

The path:

```text
F:\shit\some files of work\testing module
```

only exists on **your Windows computer**.

If you deploy the FastAPI application to Render, Render cannot write to:

```text
F:\shit\...
```

because that drive doesn't exist on the Render server.

You would instead need something like:

```python
STORAGE_ROOT = Path("/app/storage")
```

or, more appropriately for a production deployment, use persistent/object storage.

Also, Render's filesystem behavior means you should **not treat the application's local filesystem as permanent persistent storage** unless you specifically configure an appropriate persistent disk. For production, generated graph files are generally better stored in object storage such as S3-compatible storage, Cloudflare R2, etc.

So I would structure your code now so that the storage location is configurable through an environment variable.

For example:

```python
STORAGE_ROOT = Path(
    os.getenv(
        "GRAPH_STORAGE_PATH",
        r"F:\shit\some files of work\testing module",
    )
)
```

Then locally:

```text
GRAPH_STORAGE_PATH=F:\shit\some files of work\testing module
```

and on the server you can configure a different path.

That requires adding:

```python
import os
```

to `api.py`.

I recommend doing this now rather than hard-coding the Windows path into the API.

---

## 7. One more thing: don't return the raw LLM response unless you actually need it

You currently have four files because `core.py` intentionally saves:

```text
_graph.json
_graph.html
_tree.html
_llm_response.txt
```

The raw response can be very large.

Your API currently returns the actual graph:

```json
"graph": {...}
```

but **not the contents of the raw response**, which is good.

It only returns:

```json
"llm_response": {
    "filename": "...",
    "url": "..."
}
```

So the client can retrieve it if necessary.

That is a better API design.

---

## 8. One dependency is already correct

Your `pyproject.toml` contains:

```toml
"fastapi==0.141.1",
"uvicorn==0.52.3",
"python-multipart==0.0.32"
```

`python-multipart` is particularly important because you are using:

```python
File(...)
Form(...)
UploadFile
```

without it, FastAPI will not be able to process the multipart form upload correctly.

So keep that dependency.

---

## 9. Test it

Start:

```powershell
uvicorn semantica_graph.api:app --reload
```

Then:

```text
http://127.0.0.1:8000/docs
```

Use `POST /generate-graph`.

After the request finishes, check:

```text
F:\shit\some files of work\testing module
```

You should see a UUID directory containing **exactly these four generated artifacts**:

```text
*_graph.json
*_graph.html
*_tree.html
*_llm_response.txt
```

Then copy the returned `tree_html.url` into your browser, prefixed with:

```text
http://127.0.0.1:8000
```

For example:

```text
http://127.0.0.1:8000/files/2d8c6c6f3b2f4f8c9c3d9e8a7b6c5d4e/deepseek_deepseek_v4_flash_0731_math_tree.html
```

and the interactive tree should load directly from your FastAPI server.
