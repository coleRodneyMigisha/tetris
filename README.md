# tetris
You know this one.

It shows the next piece and where the current one will land, and it speeds up every 10 lines
Clear 4 lines at once if you want the big points

- left and right to move, up to turn
- down to go faster, space to drop
- P to pause, R to restart

To run it, open a terminal in this folder and type:

```
pip install -r requirements.txt
python tetrisUI.py
```

The logic is in tetrisLogic.py if you want to see how it works. To run the tests: `python -m unittest testTetris.py`

It works on Android too. Get the APK from the Releases page, open it on your phone and allow the install (on a Samsung, you may have to switch off Auto Blocker first)
Drag to move, tap to turn, pull down to go faster, flick down to drop, tap the score to pause

Feel free to try it out
Thank You!
