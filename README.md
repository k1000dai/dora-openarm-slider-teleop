# dora-openarm-slider-teleop

A simple [dora-rs](https://dora-rs.ai/) node that lets you teleoperate OpenArm
joints with on-screen sliders. Designed as a friendly first node — pure Python
with `tkinter` (ships with Python, works on macOS once Tk is installed), no
GPU, no VR headset, no IK.

## What it does

- Opens a small window with 16 sliders: 7 arm joints + 1 gripper joint, per arm.
- Slider ranges and home values match the `openarm_v20_bimanual.xml` ctrl
  limits and the `home` keyframe, so the simulated arm stays put on startup.
- On every `tick`, sends the current slider values as `position_left` and
  `position_right` (`float32[8]`) — the shape that `dora-openarm-mujoco`
  expects to drive the simulated arms.

## Inputs / outputs

| Direction | Name             | Type           |
| --------- | ---------------- | -------------- |
| input     | `tick`           | any (timer)    |
| output    | `status`         | string         |
| output    | `position_right` | `float32[8]`   |
| output    | `position_left`  | `float32[8]`   |

## macOS note

Homebrew's `python@3.11` does not ship Tk. Install it once with:

```sh
brew install python-tk@3.11
```

## License

Licensed under the Apache License 2.0.

Copyright 2026 Enactic, Inc.
