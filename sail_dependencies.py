#!/usr/bin/env python3
"""Write the extra dependencies of s2n-bignum's Sail proofs.

    python3 sail_dependencies.py /path/to/s2n-bignum > s2n_bignum-dependencies.json

A Sail proof driver, tools/sail/proofs/<suite>.ml, loads its generated model
with `loadt "tools/sail/_build/<name>.ml"`. ci/check.py copies the model
there from tools/sail/generated/<name>.ml, so in the repository the load
names no file. So:

- the driver gets the model from generated/;
- the model, which loads nothing itself, gets what the driver loads before it;
- an Arm driver (arm-*.ml) also gets arm/proofs/base.ml, which
  tools/sail/check-proof.sh loads (or links, compiled) before it.

The result is the input of hol-doc's `extra_dependencies`
(hol-language-server's --extra-dependencies): {file: [files loaded before
it]}, workspace-relative, `$/` = HOL Light."""

import json
import os
import re
import subprocess
import sys

LOAD = re.compile(r'^\s*(needs|loads|loadt)\s+"([^"]+)"', re.M)
BUILD = "tools/sail/_build/"


def main() -> None:
    project = sys.argv[1]
    drivers = subprocess.run(["git", "-C", project, "ls-files", "tools/sail/proofs/*.ml"],
                             capture_output=True, text=True, check=True).stdout.split()
    result: dict[str, list[str]] = {}
    for driver in sorted(drivers):
        with open(os.path.join(project, driver), encoding="utf-8") as f:
            # Comments may mention loads; drop them first (not nested).
            text = re.sub(r"\(\*.*?\*\)", "", f.read(), flags=re.S)
        before: list[str] = []
        if os.path.basename(driver).startswith("arm-"):
            before.append("arm/proofs/base.ml")
            result.setdefault(driver, []).append("arm/proofs/base.ml")
        for command, name in LOAD.findall(text):
            if name.startswith(BUILD):
                model = "tools/sail/generated/" + name[len(BUILD):]
                if os.path.exists(os.path.join(project, model)):
                    result.setdefault(driver, []).append(model)
                    deps = result.setdefault(model, [])
                    deps += [b for b in before if b not in deps]
                continue
            # `loads` names a file of HOL Light; `needs` and `loadt` one of the
            # repository if there is one, else of HOL Light.
            if command != "loads" and os.path.exists(os.path.join(project, name)):
                before.append(name)
            else:
                before.append("$/" + name)
    json.dump(result, sys.stdout, indent=1, sort_keys=True)
    print()


if __name__ == "__main__":
    main()
