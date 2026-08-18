# semantica-graph

A reusable Python package and CLI that:

1. Reads a PDF.
2. Converts the PDF to Markdown with PyMuPDF4LLM.
3. Sends the extracted document to an OpenRouter model through the OpenAI SDK.
4. Extracts the graph JSON from the model's response.
5. Saves the graph JSON and Semantica HTML visualization.
6. Returns the parsed graph as a Python dictionary from `get_graph()`.

## Installation

From the package directory:

```bash
python -m pip install -e .
```

Install from a normal project index with:

```bash
python -m pip install .
```

## API key

Set your OpenRouter key in the environment. Do not hard-code it in source code.

PowerShell:

```powershell
$env:OPENROUTER_API_KEY = "sk-or-v1-..."
```

Command Prompt:

```cmd
set OPENROUTER_API_KEY=sk-or-v1-...
```

## Python API

```python
from semantica_graph import get_graph

result = get_graph(
    model_name="deepseek/deepseek-v4-flash-0731",
    input_pdf_file_location=r"C:\data\chapter.pdf",
    output_save_location=r"C:\data\graph_outputs",
)

print(result)
```

The output directory will contain:

```text
<model>_<pdf>_graph.json
<model>_<pdf>_graph.html
<model>_<pdf>_llm_response.txt
```

## CLI

```bash
semantica-graph "C:\data\chapter.pdf" "C:\data\graph_outputs"
```

Specify another model:

```bash
semantica-graph "C:\data\chapter.pdf" "C:\data\graph_outputs" --model "deepseek/deepseek-v4-flash-0731"
```

You can also run the module directly:

```bash
python -m semantica_graph.cli "C:\data\chapter.pdf" "C:\data\graph_outputs"
```

## Project layout

```text
semantica-graph/
├── semantica_graph/
│   ├── __init__.py
│   ├── cli.py
│   └── core.py
├── .env.example
├── README.md
├── pyproject.toml
└── requirements.txt
```
# Important
You will need to run `python -m pip install -e .` again if you change the installation dependencies (adding another package for example) in your `.toml` file. 

# more info
You do **not** normally run:

```powershell
python -m pip install -e .
```

every time you use the module.

The important distinction is **where the package is installed** and **which Python environment you're using**.

### 1. If you're developing the module locally

Suppose your module is here:

```text
C:\Projects\semantica-graph\
├── pyproject.toml
├── semantica_graph\
│   ├── __init__.py
│   ├── core.py
│   └── ...
```

You run this **once for a particular Python environment**:

```powershell
cd C:\Projects\semantica-graph
python -m pip install -e .
```

The `-e` means **editable installation**.

After that, any project using the **same Python environment** can do:

```python
from semantica_graph import get_graph
```

without reinstalling it every time.

---

### 2. What happens when you create a new project?

For example:

```text
C:\Projects\
    semantica-graph\
    project-A\
    project-B\
    project-C\
```

If all three projects use the same Python environment, you install the package once:

```powershell
python -m pip install -e C:\Projects\semantica-graph
```

Then:

**project A**

```python
from semantica_graph import get_graph
```

**project B**

```python
from semantica_graph import get_graph
```

**project C**

```python
from semantica_graph import get_graph
```

No additional installation is necessary.

---

### 3. But virtual environments change this

This is the part that usually causes confusion.

Suppose you have:

```text
project-A/
    .venv/

project-B/
    .venv/
```

These are **two separate Python environments**.

If you install your package into `project-A/.venv`:

```powershell
project-A\.venv\Scripts\activate
python -m pip install -e C:\Projects\semantica-graph
```

then `project-A` can import it.

But `project-B` cannot automatically import it, because `project-B/.venv` is a different environment.

You would install it there too:

```powershell
project-B\.venv\Scripts\activate
python -m pip install -e C:\Projects\semantica-graph
```

So the rule is:

> **Installation is once per Python environment, not once per project.**

---

## 4. Why `-e` is useful for your situation

You are developing this module yourself, so I recommend:

```powershell
python -m pip install -e C:\Projects\semantica-graph
```

The `-e` creates an **editable installation**.

For example, you install it once:

```text
C:\Projects\semantica-graph\
```

Then modify:

```text
C:\Projects\semantica-graph\semantica_graph\core.py
```

Your other project immediately sees the modified code.

You don't have to repeatedly run:

```powershell
pip install ...
```

after every change.

---

## 5. Example with your graph project

Imagine you have:

```text
C:\Development\
│
├── semantica-graph\
│   ├── pyproject.toml
│   └── semantica_graph\
│       ├── __init__.py
│       ├── core.py
│       ├── cli.py
│       └── prompt.py
│
└── my-graph-project\
    ├── .venv\
    └── main.py
```

Activate your project's environment:

```powershell
cd C:\Development\my-graph-project
.\.venv\Scripts\activate
```

Then install your module into that environment:

```powershell
python -m pip install -e C:\Development\semantica-graph
```

Now `main.py` can simply contain:

```python
from semantica_graph import get_graph

graph = get_graph(
    model_name="deepseek/deepseek-v4-flash-0731",
    input_pdf_file_location=r"C:\Documents\math.pdf",
    output_save_location=r"C:\Documents\graph_output",
)

print(graph)
```

---

## 6. What if you later make another project?

Suppose you create:

```text
C:\Development\
├── semantica-graph\
├── textbook-project\
│   └── .venv\
└── research-project\
    └── .venv\
```

Because `textbook-project` and `research-project` have separate `.venv`s, install your module into each environment:

```powershell
# textbook-project
python -m pip install -e C:\Development\semantica-graph
```

and:

```powershell
# research-project
python -m pip install -e C:\Development\semantica-graph
```

You are **not copying the module into either project**.

Both environments point to your single source directory:

```text
C:\Development\semantica-graph\
```

That's one of the major advantages of packaging it properly.

---

## 7. There is another option: install it normally

Instead of:

```powershell
python -m pip install -e C:\Development\semantica-graph
```

you can eventually build/install it normally:

```powershell
python -m pip install C:\Development\semantica-graph
```

The difference is:

|                                           | Editable `-e` | Normal          |
| ----------------------------------------- | ------------- | --------------- |
| Install once                              | Yes           | Yes             |
| Modify source and immediately see changes | **Yes**       | No              |
| Good for development                      | **Yes**       | Less convenient |
| Good for distributing package             | Not usually   | **Yes**         |

For your current development, **use `-e`**.

---

### The simplest mental model

Think of it this way:

```text
Your module
    │
    │ pip install -e
    ▼
Python environment
    │
    ├── Project A can import it
    ├── Project B can import it
    └── Project C can import it
```

But if you create another Python environment:

```text
Your module
    │
    ├── Environment A ── installed ✓
    │      ├── Project A
    │      └── Project B
    │
    └── Environment B ── not installed ✗
           └── Project C
```

Then you install it into Environment B as well.

So **you don't install it every time you write `from semantica_graph import get_graph`**. You install it when you set up a Python environment that needs the package.

# Example usage
Yes. Assuming you have already installed the module with:

```powershell
python -m pip install -e "E:\path\to\semantica-graph"
```

and your `OPENROUTER_API_KEY` is configured, run this from PowerShell:

```powershell
semantica-graph `
  "E:\shit\some files of work\testing module\BCS101 -FOCP.pdf" `
  "E:\shit\some files of work\testing module"
```

The two positional arguments are:

```text
1. Input PDF
2. Output directory
```

So in your case:

```text
Input:
E:\shit\some files of work\testing module\BCS101 -FOCP.pdf

Output:
E:\shit\some files of work\testing module
```

### If you want to explicitly specify the model

```powershell
semantica-graph `
  "E:\shit\some files of work\testing module\BCS101 -FOCP.pdf" `
  "E:\shit\some files of work\testing module" `
  --model "deepseek/deepseek-v4-flash-0731"
```

The backtick `` ` `` is PowerShell's line-continuation character. You can also put everything on one line:

```powershell
semantica-graph "E:\shit\some files of work\testing module\BCS101 -FOCP.pdf" "E:\shit\some files of work\testing module" --model "deepseek/deepseek-v4-flash-0731"
```

### What it should produce

Because the input file is:

```text
BCS101 -FOCP.pdf
```

the module should derive the filename from the PDF and create output files in:

```text
E:\shit\some files of work\testing module\
```

approximately:

```text
deepseek_deepseek_v4_flash_0731_BCS101_FOCP_graph.json
deepseek_deepseek_v4_flash_0731_BCS101_FOCP_graph.html
deepseek_deepseek_v4_flash_0731_BCS101_FOCP_llm_response.txt
```

The `.json` is the extracted graph, the `.html` is the interactive Semantica visualization, and the `.txt` is the raw model response, which is useful if JSON extraction fails.

If PowerShell says **`semantica-graph is not recognized`**, use the module directly instead:

```powershell
python -m semantica_graph.cli "E:\shit\some files of work\testing module\BCS101 -FOCP.pdf" "E:\shit\some files of work\testing module"
```

That latter command is also the one I'd use initially to verify that the package is installed correctly.
