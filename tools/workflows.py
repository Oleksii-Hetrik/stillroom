"""Produce matching LiteGraph 0.4 editor files and server API prompts."""

from settings import ROOT, COMFY
import json, shutil, sys
from uuid import uuid5, NAMESPACE_URL


def build(name, source, mode, voice, tone, engine="Kokoro"):
    image = mode in ("image", "ocr")
    nodes = []
    links = []
    api = {}

    def node(n, kind, title, pos, size, widgets, values, source_link=None, output=None):
        inputs = []
        if source_link:
            key, typ, prev = source_link
            link = len(links) + 1
            links.append([link, prev, 0, n, 0, typ])
            inputs.append(dict(name=key, type=typ, link=link))
            values[key] = [str(prev), 0]
            next(no for no in nodes if no["id"] == prev)["outputs"][0]["links"].append(
                link
            )
        outputs = (
            []
            if not output
            else [dict(name=output[0], type=output[1], links=[], slot_index=0)]
        )
        api[str(n)] = dict(class_type=kind, inputs=values, _meta=dict(title=title))
        nodes.append(
            dict(
                id=n,
                type=kind,
                title=title,
                pos=pos,
                size=size,
                flags={},
                order=len(nodes),
                mode=0,
                inputs=inputs,
                outputs=outputs,
                properties={"Node name for S&R": kind},
                widgets_values=widgets,
                color="#25413e",
                bgcolor="#192c2b",
            )
        )

    if image:
        node(
            4,
            "LoadImage",
            "Source  /  choose image",
            [30, 180],
            [320, 330],
            ["stillroom-temperature.png", "image"],
            dict(image="stillroom-temperature.png"),
            output=("IMAGE", "IMAGE"),
        )
        nodes[0]["outputs"].append(
            dict(name="MASK", type="MASK", links=[], slot_index=1)
        )
        node(
            1,
            "StillroomImage",
            "Interpret  /  Qwen3-VL",
            [400, 180],
            [275, 110],
            [mode],
            dict(mode=mode),
            ("image", "IMAGE", 4),
            ("script", "STRING"),
        )
    else:
        node(
            1,
            "StillroomPrepare",
            "Source  /  " + name,
            [180, 180],
            [490, 310],
            [source, mode, True],
            dict(source=source, mode=mode, describe_links=True),
            output=("script", "STRING"),
        )
    node(
        2,
        "StillroomSpeak",
        "Narrator  /  " + voice,
        [745, 180],
        [310, 155],
        [engine, voice, tone],
        dict(engine=engine, voice=voice, tone=tone),
        ("script", "STRING", 1),
        ("AUDIO", "AUDIO"),
    )
    node(
        3,
        "SaveAudio",
        "Listen  /  FLAC",
        [1120, 180],
        [340, 180],
        ["Stillroom/" + name],
        dict(filename_prefix="Stillroom/" + name),
        ("audio", "AUDIO", 2),
        ("audio", "AUDIO"),
    )
    graph = dict(
        id=str(uuid5(NAMESPACE_URL, "stillroom/" + name)),
        revision=0,
        last_node_id=max(x["id"] for x in nodes),
        last_link_id=len(links),
        nodes=nodes,
        links=links,
        groups=[],
        config={},
        extra={"ds": {"scale": 0.85, "offset": [24, 40]}},
        version=0.4,
    )
    for typ, obj in [("api", api), ("editor", graph)]:
        out = ROOT / "workflows" / typ
        out.mkdir(parents=True, exist_ok=True)
        (out / (name + ".json")).write_text(
            json.dumps(obj, indent=2, ensure_ascii=False) + "\n", encoding="utf8"
        )


def install():
    node = COMFY / "custom_nodes" / "stillroom_reader"
    node.mkdir(exist_ok=True)
    (node / "workspace.txt").write_text(str(ROOT), encoding="utf8")
    shutil.copy2(ROOT / "comfy_node" / "__init__.py", node / "__init__.py")
    target = COMFY / "user" / "default" / "workflows" / "Stillroom"
    target.mkdir(parents=True, exist_ok=True)
    for file in (ROOT / "workflows" / "editor").glob("*.json"):
        shutil.copy2(file, target / file.name)
    shutil.copy2(
        ROOT / "examples" / "temperature.png",
        COMFY / "input" / "stillroom-temperature.png",
    )


if __name__ == "__main__":

    def sample(name):
        return (ROOT / "examples" / name).read_text(encoding="utf8")

    build("01 Quiet study", sample("field-notes.md"), "auto", "Velvet", "Soft")
    build("02 Code walkthrough", sample("threshold.py"), "code", "Scout", "Natural")
    build("03 Table review", sample("results.csv"), "table", "Major", "Focused")
    build("04 Describe a chart", "", "image", "Atlas", "Natural")
    build("05 Read a scan", "", "ocr", "Piper", "Natural")
    build(
        "06 Whisper experiment",
        "Take a slow breath. We can go through this one sentence at a time.",
        "script",
        "Velvet",
        "Soft",
        "VoiceDesign",
    )
    if "--install" in sys.argv:
        install()
