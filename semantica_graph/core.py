from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any

import pymupdf4llm
from openai import OpenAI

from semantica.visualization import KGVisualizer

from .prompt import GRAPH_EXTRACTION_PROMPT
from dotenv import load_dotenv
load_dotenv()
def _get_api_key() -> str:
    api_key = os.getenv("OPENROUTER_API_KEY")

    if not api_key:
        raise RuntimeError(
            "OPENROUTER_API_KEY is not set. "
            "Set it in the environment or in a .env file."
        )

    return api_key

DEFAULT_MODEL_NAME = "deepseek/deepseek-v4-flash-0731"
DEFAULT_OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"


class GraphGenerationError(RuntimeError):
    """Raised when graph generation fails."""


class JSONExtractionError(ValueError):
    """Raised when no valid graph JSON object can be extracted."""


def sanitize_filename(name: str) -> str:
    """Return a filesystem-safe filename component.

    Keeps ASCII letters, digits, and underscores. Every other character
    is replaced with an underscore.
    """
    return re.sub(r"[^A-Za-z0-9_]", "_", name)


def _remove_json_comments(text: str) -> str:
    """Remove // and # comments outside JSON strings."""
    result: list[str] = []
    i = 0
    in_string = False
    escaped = False

    while i < len(text):
        char = text[i]

        if in_string:
            result.append(char)
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                in_string = False
            i += 1
            continue

        if char == '"':
            in_string = True
            result.append(char)
            i += 1
            continue

        if char == "/" and i + 1 < len(text) and text[i + 1] == "/":
            result.extend((" ", " "))
            i += 2
            while i < len(text) and text[i] not in "\r\n":
                result.append(" ")
                i += 1
            continue

        if char == "#":
            result.append(" ")
            i += 1
            while i < len(text) and text[i] not in "\r\n":
                result.append(" ")
                i += 1
            continue

        result.append(char)
        i += 1

    return "".join(result)


def _format_error_context(
    text: str,
    line_number: int,
    column_number: int,
    context_lines: int = 8,
) -> str:
    """Return lines around a JSON parsing error."""
    lines = text.splitlines()
    error_index = line_number - 1
    start = max(0, error_index - context_lines)
    end = min(len(lines), error_index + context_lines + 1)

    output: list[str] = []
    for index in range(start, end):
        marker = " >>> " if index == error_index else "     "
        output.append(f"{marker}{index + 1:>6}: {lines[index]}")

    if 0 <= error_index < len(lines):
        output.append(" " * (13 + max(0, column_number - 1)) + "^")

    return "\n".join(output)


def extract_json(text: str, error_context_lines: int = 8) -> dict[str, Any]:
    """Extract the outer graph JSON object from arbitrary model output.

    The expected root begins with ``{"entities": [``. The function tolerates
    prose, markdown fences, // comments, and # comments outside JSON strings.
    """
    start_pattern = re.compile(
        r'\{\s*"entities"\s*:\s*\[',
        re.IGNORECASE | re.DOTALL,
    )
    match = start_pattern.search(text)
    if not match:
        raise JSONExtractionError(
            'Could not find a JSON object beginning with {"entities": ['
        )

    start = match.start()
    depth = 0
    in_string = False
    escaped = False

    for i in range(start, len(text)):
        char = text[i]

        if in_string:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                in_string = False
            continue

        if char == '"':
            in_string = True
            continue

        if char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
            if depth == 0:
                candidate = text[start : i + 1]
                cleaned_candidate = _remove_json_comments(candidate)
                try:
                    result = json.loads(cleaned_candidate)
                except json.JSONDecodeError as exc:
                    context = _format_error_context(
                        candidate,
                        exc.lineno,
                        exc.colno,
                        context_lines=error_context_lines,
                    )
                    raise JSONExtractionError(
                        "The graph JSON was found, but it contains invalid JSON.\n\n"
                        f"Error: {exc.msg}\n"
                        f"Line: {exc.lineno}\n"
                        f"Column: {exc.colno}\n\n"
                        f"Context around the error:\n{context}"
                    ) from exc

                if not isinstance(result, dict):
                    raise JSONExtractionError("Extracted JSON root is not an object.")

                return result

    raise JSONExtractionError(
        "The graph JSON appears to be incomplete: the outer '{' was found, "
        "but its matching '}' was not."
    )


def _load_prompt(prompt_file: str | Path | None) -> str:
    """Load the base extraction prompt."""
    if prompt_file is not None:
        prompt_path = Path(prompt_file)
        if not prompt_path.is_file():
            raise FileNotFoundError(f"Prompt file not found: {prompt_path}")
        return prompt_path.read_text(encoding="utf-8")

    return GRAPH_EXTRACTION_PROMPT


def _extract_pdf_to_markdown(pdf_path: Path) -> str:
    """Convert a PDF to markdown using PyMuPDF4LLM."""
    if not pdf_path.is_file():
        raise FileNotFoundError(f"Input PDF file not found: {pdf_path}")

    if pdf_path.suffix.lower() != ".pdf":
        raise ValueError(f"Input file must be a PDF: {pdf_path}")

    return pymupdf4llm.to_markdown(pdf_path, write_images=False)


def _build_prompt(extracted_content: str, prompt_file: str | Path | None) -> str:
    return _load_prompt(prompt_file) + "\nDOCUMENT CONTENT:\n" + extracted_content


def _get_openrouter_client(api_key: str | None = None) -> OpenAI:
    key = api_key or os.getenv("OPENROUTER_API_KEY")
    if not key:
        raise EnvironmentError(
            "OPENROUTER_API_KEY is not set. Set it in the environment or pass api_key."
        )

    return OpenAI(
        base_url=DEFAULT_OPENROUTER_BASE_URL,
        api_key=key,
    )


def _call_llm(
    client: OpenAI,
    model_name: str,
    prompt: str,
    reasoning_enabled: bool = False,
) -> str:
    response = client.chat.completions.create(
        model=model_name,
        messages=[{"role": "user", "content": prompt}],
        extra_body={"reasoning": {"enabled": reasoning_enabled}},
    )

    content = response.choices[0].message.content
    if not content:
        raise GraphGenerationError("The LLM returned an empty response.")

    return content


def _write_graph_json(graph: dict[str, Any], path: Path) -> None:
    path.write_text(
        json.dumps(graph, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def _write_tree_visualization(
    data: dict[str, Any],
    path: Path,
) -> None:
    """Save the dictionary as an interactive collapsible D3 tree.

    The generated HTML is self-contained with respect to the data:
    the Python dictionary is serialized directly into the HTML.

    D3 is loaded from its CDN at runtime.
    """


    
    # ---------------------------------------------------------
    # Convert the Python dictionary into JSON that can safely
    # be embedded inside JavaScript.
    # ---------------------------------------------------------

    data_json = json.dumps(
        data,
        ensure_ascii=False,
    )

    # Prevent an accidental </script> sequence inside model-generated
    # text from terminating the script element.
    data_json = data_json.replace("</", "<\\/")

    # ---------------------------------------------------------
    # HTML + CSS + JavaScript
    # ---------------------------------------------------------

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">

<meta
    name="viewport"
    content="width=device-width, initial-scale=1.0"
>

<title>Graph Dictionary Tree</title>

<script src="https://cdn.jsdelivr.net/npm/d3@7"></script>

<style>

    html,
    body {{
        margin: 0;
        padding: 0;
        width: 100%;
        height: 100%;
        overflow: hidden;
        font-family: Arial, Helvetica, sans-serif;
        background: #f5f7fa;
    }}

    #toolbar {{
        position: fixed;
        top: 0;
        left: 0;
        right: 0;
        height: 52px;

        display: flex;
        align-items: center;
        gap: 10px;

        padding: 0 16px;

        background: white;
        border-bottom: 1px solid #d8dde5;

        z-index: 10;
    }}

    #toolbar button {{
        border: 1px solid #c7ced8;
        background: white;
        border-radius: 6px;

        padding: 7px 12px;

        cursor: pointer;
        font-size: 13px;
    }}

    #toolbar button:hover {{
        background: #f0f3f7;
    }}

    #info {{
        margin-left: auto;
        color: #687384;
        font-size: 13px;
    }}

    #tree-container {{
        position: absolute;

        top: 52px;
        left: 0;
        right: 0;
        bottom: 0;

        overflow: hidden;
    }}

    svg {{
        width: 100%;
        height: 100%;
        display: block;
    }}

    .node circle {{
        stroke: white;
        stroke-width: 2px;
        cursor: pointer;
    }}

    .node text {{
        font-size: 13px;
        pointer-events: none;
        user-select: none;
    }}

    .link {{
        fill: none;
        stroke: #aeb7c4;
        stroke-width: 1.4px;
    }}

    .node-label-key {{
        font-weight: 600;
    }}

    .node-label-value {{
        fill: #596575;
    }}

    .tooltip {{
        position: absolute;

        padding: 10px 12px;

        max-width: 500px;

        background: rgba(25, 30, 38, 0.96);
        color: white;

        border-radius: 6px;

        font-size: 12px;
        line-height: 1.45;

        pointer-events: none;

        opacity: 0;
        transition: opacity 0.1s;

        z-index: 20;

        white-space: pre-wrap;
        overflow-wrap: anywhere;
    }}

</style>
</head>

<body>

<div id="toolbar">

    <button id="collapse-button">
        Collapse All
    </button>

    <button id="expand-button">
        Expand All
    </button>

    <button id="reset-button">
        Reset View
    </button>

    <span id="info"></span>

</div>

<div id="tree-container"></div>

<div id="tooltip" class="tooltip"></div>

<script>

const DATA = {data_json};

// ---------------------------------------------------------
// Configuration
// ---------------------------------------------------------

const container = document.getElementById("tree-container");

const tooltip = document.getElementById("tooltip");

const width = container.clientWidth;

const height = container.clientHeight;

// Horizontal spacing between hierarchy levels.
const DX = 240;

// Vertical spacing between nodes.
const DY = 36;

// ---------------------------------------------------------
// Convert arbitrary JSON into D3 hierarchy data.
// ---------------------------------------------------------

function convertToHierarchy(value, name) {{

    // -----------------------------------------------------
    // Dictionary / object
    // -----------------------------------------------------

    if (
        value !== null &&
        typeof value === "object" &&
        !Array.isArray(value)
    ) {{

        const children = Object.entries(value).map(
            ([key, childValue]) =>
                convertToHierarchy(childValue, key)
        );

        return {{
            name: name,
            kind: "object",
            value: value,
            children: children
        }};
    }}

    // -----------------------------------------------------
    // Array
    // -----------------------------------------------------

    if (Array.isArray(value)) {{

        const children = value.map(
            (childValue, index) =>
                convertToHierarchy(
                    childValue,
                    `[${{index}}]`
                )
        );

        return {{
            name: name,
            kind: "array",
            value: value,
            children: children
        }};
    }}

    // -----------------------------------------------------
    // Primitive
    // -----------------------------------------------------

    return {{
        name: name,
        kind: "value",
        value: value,
        children: []
    }};
}}

// ---------------------------------------------------------
// Construct hierarchy.
// ---------------------------------------------------------

const root = d3.hierarchy(
    convertToHierarchy(DATA, "graph")
);

// ---------------------------------------------------------
// Count data.
// ---------------------------------------------------------

let nodeCount = 0;

root.each(() => nodeCount++);

document.getElementById("info").textContent =
    `${{nodeCount.toLocaleString()}} nodes`;

// ---------------------------------------------------------
// SVG.
// ---------------------------------------------------------

const svg = d3.select("#tree-container")
    .append("svg")
    .attr("width", "100%")
    .attr("height", "100%");

const viewport = svg.append("g");

const linksGroup = viewport.append("g");
const nodesGroup = viewport.append("g");

// ---------------------------------------------------------
// Zoom / pan.
// ---------------------------------------------------------

const zoom = d3.zoom()
    .scaleExtent([0.1, 3])
    .on("zoom", event => {{
        viewport.attr(
            "transform",
            event.transform
        );
    }});

svg.call(zoom);

// ---------------------------------------------------------
// Colors based on node type.
// ---------------------------------------------------------

function nodeColor(node) {{

    if (node.data.kind === "object") {{
        return "#377dff";
    }}

    if (node.data.kind === "array") {{
        return "#8b5cf6";
    }}

    return "#6b7280";
}}

// ---------------------------------------------------------
// Value display.
// ---------------------------------------------------------

function displayValue(node) {{

    if (node.data.kind !== "value") {{
        return "";
    }}

    if (node.data.value === null) {{
        return "null";
    }}

    if (typeof node.data.value === "string") {{

        const value = node.data.value;

        if (value.length > 80) {{
            return value.substring(0, 77) + "...";
        }}

        return value;
    }}

    return String(node.data.value);
}}

// ---------------------------------------------------------
// Update.
// ---------------------------------------------------------

function update(source) {{

    const treeLayout = d3.tree()
        .nodeSize([DY, DX]);

    treeLayout(root);

    const nodes = root.descendants();

    const links = root.links();

    // -----------------------------------------------------
    // Links
    // -----------------------------------------------------

    const linkSelection = linksGroup
        .selectAll(".link")
        .data(
            links,
            d => `${{
                d.target
                    .data
                    .__tree_id || ""
            }}`
        );

    linkSelection
        .join(
            enter => enter
                .append("path")
                .attr("class", "link")
                .attr("d", d => linkPath(d)),
            update => update.attr(
                "d",
                d => linkPath(d)
            ),
            exit => exit.remove()
        );

    // -----------------------------------------------------
    // Nodes
    // -----------------------------------------------------

    const nodeSelection = nodesGroup
        .selectAll(".node")
        .data(
            nodes,
            d => d.data.__tree_id
        );

    const nodeEnter = nodeSelection
        .enter()
        .append("g")
        .attr("class", "node")
        .attr(
            "transform",
            d =>
                `translate(${{d.y}},${{d.x}})`
        );

    nodeEnter
        .append("circle")
        .attr("r", 7)
        .attr("fill", nodeColor)
        .on("click", (event, d) => {{

            event.stopPropagation();

            if (d.children) {{

                d._children = d.children;
                d.children = null;

            }} else {{

                d.children = d._children;
                d._children = null;
            }}

            update(d);

        }})
        .on("mouseenter", (event, d) => {{

            let text =
                `${{d.data.name}}\\n`;

            if (d.data.kind === "value") {{
                text +=
                    `Value: ${{displayValue(d)}}`;
            }} else if (d.data.kind === "array") {{
                text +=
                    `Array (${{d.data.value.length}} items)`;
            }} else {{
                text += "Object";
            }}

            tooltip.textContent = text;

            tooltip.style.left =
                (event.pageX + 12) + "px";

            tooltip.style.top =
                (event.pageY + 12) + "px";

            tooltip.style.opacity = "1";
        }})
        .on("mouseleave", () => {{
            tooltip.style.opacity = "0";
        }});

    nodeEnter
        .append("text")
        .attr("x", 12)
        .attr("dy", "0.35em")
        .each(function(d) {{

            const text = d3.select(this);

            text.append("tspan")
                .attr("class", "node-label-key")
                .text(d.data.name);

            const value =
                displayValue(d);

            if (value) {{

                text.append("tspan")
                    .attr("class", "node-label-value")
                    .text(`: ${{value}}`);
            }}
        }});

    nodeSelection.exit().remove();

}}

// ---------------------------------------------------------
// Link path.
// ---------------------------------------------------------

function linkPath(d) {{

    const source = d.source;
    const target = d.target;

    const midY =
        (source.y + target.y) / 2;

    return `
        M ${{source.y}},${{source.x}}
        C ${{midY}},${{source.x}}
          ${{midY}},${{target.x}}
          ${{target.y}},${{target.x}}
    `;
}}

// ---------------------------------------------------------
// Assign stable IDs.
// ---------------------------------------------------------

let nextId = 0;

root.each(node => {{
    node.data.__tree_id = nextId++;
}});

// ---------------------------------------------------------
// Collapse large branches initially.
//
// This is important when the dictionary contains a very
// large number of entities and relationships.
// ---------------------------------------------------------

function collapse(node) {{

    if (!node.children) {{
        return;
    }}

    node._children = node.children;

    node.children.forEach(
        child => collapse(child)
    );

    node.children = null;
}}

// ---------------------------------------------------------
// Expand recursively.
// ---------------------------------------------------------

function expand(node) {{

    if (node._children) {{
        node.children = node._children;
        node._children = null;
    }}

    if (node.children) {{
        node.children.forEach(
            child => expand(child)
        );
    }}
}}

// ---------------------------------------------------------
// Initial state.
//
// Keep the root open, while collapsing everything below it.
// This prevents a huge document from rendering thousands of
// nodes immediately.
// ---------------------------------------------------------

if (root.children) {{

    root.children.forEach(
        child => collapse(child)
    );
}}

update(root);

// ---------------------------------------------------------
// Buttons.
// ---------------------------------------------------------

document.getElementById(
    "collapse-button"
).addEventListener(
    "click",
    () => {{

        if (root.children) {{
            root.children.forEach(
                child => collapse(child)
            );
        }}

        update(root);
    }}
);

document.getElementById(
    "expand-button"
).addEventListener(
    "click",
    () => {{

        expand(root);
        update(root);
    }}
);

// ---------------------------------------------------------
// Reset zoom.
// ---------------------------------------------------------

document.getElementById(
    "reset-button"
).addEventListener(
    "click",
    () => {{

        svg.transition()
            .duration(300)
            .call(
                zoom.transform,
                d3.zoomIdentity
            );
    }}
);

</script>

</body>
</html>
"""

    path.write_text(
        html,
        encoding="utf-8",
    )



def _write_visualization(graph: dict[str, Any], path: Path) -> None:
    viz = KGVisualizer(layout="force", color_scheme="vibrant")
    fig = viz.visualize_network(
        graph=graph,
        output="html",
        file_path=str(path),
        node_color_by="type",
        node_size_by=None,
        hover_data=["description"],
    )
    # semantica writes the HTML through file_path. Some versions of the
    # library return a figure object, others may return None. We do not call
    # fig.show() here because this is a reusable library/CLI module.
    _ = fig


def get_graph(
    model_name: str = DEFAULT_MODEL_NAME,
    input_pdf_file_location: str | None = None,
    output_save_location: str | None = None,
) -> dict[str, Any]:

    if input_pdf_file_location is None:
        raise ValueError(
            "input_pdf_file_location must be provided."
        )

    if output_save_location is None:
        raise ValueError(
            "output_save_location must be provided."
        )

    if not model_name.strip():
        raise ValueError(
            "model_name must not be empty."
        )

    pdf_path = Path(
        input_pdf_file_location
    ).expanduser().resolve()

    output_dir = Path(
        output_save_location
    ).expanduser().resolve()

    output_dir.mkdir(
        parents=True,
        exist_ok=True,
    )

    model_safe = sanitize_filename(model_name)
    pdf_safe = sanitize_filename(pdf_path.stem)

    base_name = f"{model_safe}_{pdf_safe}"

    json_path = (
        output_dir /
        f"{base_name}_graph.json"
    )

    html_path = (
        output_dir /
        f"{base_name}_graph.html"
    )

    tree_html_path = (
        output_dir /
        f"{base_name}_tree.html"
    )

    raw_response_path = (
        output_dir /
        f"{base_name}_llm_response.txt"
    )

    print("Extracting PDF...")

    extracted_content = _extract_pdf_to_markdown(
        pdf_path
    )

    prompt = _build_prompt(
        extracted_content,
        prompt_file=None,
    )

    print("Calling LLM...")

    client = _get_openrouter_client(
        _get_api_key()
    )

    raw_response = _call_llm(
        client=client,
        model_name=model_name,
        prompt=prompt,
        reasoning_enabled=False,
    )

    raw_response_path.write_text(
        raw_response,
        encoding="utf-8",
    )

    print("Extracting graph JSON...")

    graph = extract_json(raw_response)

    print("Saving graph JSON...")

    _write_graph_json(
        graph=graph,
        path=json_path,
    )

    print(
        f"JSON saved to:\n{json_path}"
    )

    print("Generating semantic graph HTML...")

    _write_visualization(
        graph=graph,
        path=html_path,
    )

    print(
        f"Graph HTML saved to:\n{html_path}"
    )

    print("Generating tree HTML...")

    _write_tree_visualization(
        data=graph,
        path=tree_html_path,
    )

    print(
        f"Tree HTML saved to:\n{tree_html_path}"
    )

    return graph
