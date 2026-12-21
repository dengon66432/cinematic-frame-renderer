# -*- coding: utf-8 -*-
"""Copy the vibe-film project template to a new directory.

Usage: python new_project.py <target_dir>
The target must not exist or be empty. Template includes the film/ renderer
package, build/ audio scripts and requirements.txt.
"""
import os
import shutil
import sys

TEMPLATE = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        "..", "assets", "template")


def main():
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    target = os.path.abspath(sys.argv[1])
    if os.path.exists(target) and os.listdir(target):
        raise SystemExit(f"target not empty: {target}")
    shutil.copytree(TEMPLATE, target, dirs_exist_ok=True)
    for sub in ("vo_edge", "vo_fit"):
        os.makedirs(os.path.join(target, "build", sub), exist_ok=True)
    print("created", target)
    print("next: pip install -r", os.path.join(target, "requirements.txt"))
    print("then edit film/timeline.py and film/scenes_*.py, see references/pipeline.md")


if __name__ == "__main__":
    main()
