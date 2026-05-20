# Copyright 2026 Enactic, Inc.
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Tkinter slider node: drives left and right OpenArm joint targets.

Outputs (per `tick`):
  - position_right : float32[8]  (joint1..joint7 + gripper)
  - position_left  : float32[8]
"""

import math
import threading
import tkinter as tk
from dataclasses import dataclass

import dora
import numpy as np
import pyarrow as pa


@dataclass(frozen=True)
class JointSpec:
    name: str
    lo: float
    hi: float
    home: float


# Ranges match openarm_v20_bimanual.xml ctrlrange; home values match the
# "home" keyframe in cell.xml (used by the demo scene).
# Note left/right asymmetry on J1, J2, and gripper.
HALF_PI = math.pi / 2
QUARTER_PI = math.pi / 4
JOINT_SPECS: dict[str, list[JointSpec]] = {
    "right": [
        JointSpec("J1",   -1.39626,    3.49066,   0.0),
        JointSpec("J2",   -0.174533,   3.31613,   0.0),
        JointSpec("J3",   -1.5708,     1.5708,    0.0),
        JointSpec("J4",    0.0,        2.44346,   HALF_PI),
        JointSpec("J5",   -1.5708,     1.5708,    0.0),
        JointSpec("J6",   -0.785398,   0.785398,  0.0),
        JointSpec("J7",   -1.5708,     1.5708,    0.0),
        JointSpec("grip", -QUARTER_PI, 0.0,       0.0),
    ],
    "left": [
        JointSpec("J1",   -3.49066,    1.39626,   0.0),
        JointSpec("J2",   -3.31613,    0.174533,  0.0),
        JointSpec("J3",   -1.5708,     1.5708,    0.0),
        JointSpec("J4",    0.0,        2.44346,   HALF_PI),
        JointSpec("J5",   -1.5708,     1.5708,    0.0),
        JointSpec("J6",   -0.785398,   0.785398,  0.0),
        JointSpec("J7",   -1.5708,     1.5708,    0.0),
        JointSpec("grip",  0.0,        QUARTER_PI, 0.0),
    ],
}


def _build_ui(state: dict, lock: threading.Lock) -> tk.Tk:
    root = tk.Tk()
    root.title("OpenArm keyboard slider teleop")

    def make_arm_column(parent: tk.Widget, side: str, col: int) -> None:
        frame = tk.LabelFrame(parent, text=f"{side} arm", padx=8, pady=8)
        frame.grid(row=0, column=col, padx=8, pady=8, sticky="n")

        def on_change(value, idx, side=side):
            with lock:
                state[side][idx] = float(value)

        for i, spec in enumerate(JOINT_SPECS[side]):
            tk.Label(frame, text=spec.name).grid(row=i, column=0, sticky="e")
            scale = tk.Scale(
                frame,
                from_=spec.lo,
                to=spec.hi,
                resolution=0.01,
                orient=tk.HORIZONTAL,
                length=280,
                command=lambda v, idx=i: on_change(v, idx),
            )
            scale.set(spec.home)
            scale.grid(row=i, column=1, padx=4, pady=2)

    make_arm_column(root, "right", col=0)
    make_arm_column(root, "left", col=1)
    return root


def _initial_state() -> dict[str, list[float]]:
    return {side: [s.home for s in specs] for side, specs in JOINT_SPECS.items()}


def _dora_loop(state: dict, lock: threading.Lock, stop: threading.Event) -> None:
    node = dora.Node()
    node.send_output("status", pa.array(["ready"]))

    for event in node:
        if stop.is_set():
            break
        if event["type"] != "INPUT" or event["id"] != "tick":
            continue

        with lock:
            right = np.array(state["right"], dtype=np.float32)
            left = np.array(state["left"], dtype=np.float32)

        node.send_output("position_right", pa.array(right, type=pa.float32()))
        node.send_output("position_left", pa.array(left, type=pa.float32()))


def main() -> None:
    """Run tkinter on the main thread and dora in a worker thread."""
    state = _initial_state()
    lock = threading.Lock()
    stop = threading.Event()

    worker = threading.Thread(
        target=_dora_loop, args=(state, lock, stop), daemon=True
    )
    worker.start()

    root = _build_ui(state, lock)
    try:
        root.mainloop()
    finally:
        stop.set()


if __name__ == "__main__":
    main()
