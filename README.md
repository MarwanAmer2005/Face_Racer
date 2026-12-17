# Face Racer 

## Python Version
Python 3.13.3

Two players sit in front of one webcam. Tilt your head to steer. Smile for a speed boost.
First car over the line wins. A computer rival races too.

## Install

    pip install opencv-python numpy pygame

## Folder

    face_racer/
      main.py  game.py  common.py  tracker.py  steering.py  expression.py  boost.py
      vision.py  inputs.py  engine.py  powerups.py  rival.py  leaderboard.py  audio.py  design.py
      models/   <- put the 3 .onnx files here (names must match exactly)
        face_detection_yunet_2023mar.onnx
        face_recognition_sface_2021dec.onnx
        facial_expression_recognition_mobilefacenet_2022july.onnx
      tests/    test_core.py  vision_check.py  render_check.py

## Run

    python main.py                 two players, webcam
    python main.py --players 1     one player
    python main.py --keys          no camera: P1 = A / D + W, P2 = LEFT / RIGHT + UP
    python main.py --names Marwan Ali
    python main.py --no-rival --mute --fullscreen
    python main.py --video clip.mp4   test with a recorded video

Keys: SPACE start / again, C calibrate again, F3 debug (fps and camera speed), ESC quit.

## Tests

    python tests/test_core.py        rules: steering, boost, leaderboard, race
    python tests/vision_check.py     camera only: prints tilt and smile numbers live
    python tests/render_check.py     plays a whole game without a window, saves pictures
    python tests/evaluate.py
    python tests/test_set.py --camera

## Who owns what (the ten parts)

| Part | File |
|---|---|
| Face tracker | tracker.py, vision.py |
| Steering | steering.py |
| Boost | boost.py, expression.py |
| Game engine | engine.py |
| Game design | design.py, game.py, audio.py |
| Power-ups | powerups.py |
| Computer rival | rival.py |
| Leaderboard | leaderboard.py |
| Test lead | tests/ |
| Report and risks | the report (write it from this README and your measurements) |

## Care and risks

The smile number says nothing about how a person feels. Test with different people.
Keep rounds short so nobody strains their neck. Ask players before recording them.
