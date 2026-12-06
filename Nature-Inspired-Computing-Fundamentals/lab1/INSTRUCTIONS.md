# Lab 1 Redo Instructions
## Your Variant: SL=0.15, G=1.25, S=1.65, D=1.95

The old report used wrong altitudes (template values). All 4 disciplines must be re-run.

---

## Overview of what you need

| Discipline | Altitude | deliverable | CSV needed | Screenshot needed |
|---|---|---|---|---|
| Downhill (D) | **1.95 m** | D1 + D2 | loops.csv + script.csv | Webots+Dashboard (D1) AND HUD final (D2) |
| Super-G (S) | **1.65 m** | D3 | loops.csv + script.csv | HUD final |
| Giant Slalom (G) | **1.25 m** | D4 | loops.csv + script.csv | HUD final |
| Slalom (SL) | **0.15 m** | D5 | loops.csv + script.csv | HUD final |

---
 
## Pre-flight: file locations

- Controller parameters: `lab1/task/NIS_01_indoor/controllers/crazyflie_module_patrol/parameters_tunable.py`
- Dashboard server: `lab1/task/NIS_01_indoor/controllers/crazyflie_module_patrol/multi_dashboard_server.py`
- World file: `lab1/task/NIS_01_indoor/worlds/crazyflie_module_patrol_1_r_stat_stand.wbt`
- Results go to: `lab1/task/NIS_01_indoor/results/STATIC_STAND_yolo26n_alt<X.XX>/cf1/`
- Report: `lab1/report/report_lab1.tex`
- Report figures: `lab1/report/figures/`

---

## Run order: start with D (easiest), end with SL (hardest)

### DISCIPLINE D — Downhill-F1 — altitude 1.95 m

**Step 1: set altitude**

In `parameters_tunable.py`, set:
```python
FLYING_ALTITUDE = 1.95
```
Leave everything else as-is (or use the tuned values from before).

**Step 2: start dashboard server** (in a terminal, keep running throughout the entire D session):
```bash
cd lab1/task/NIS_01_indoor/controllers/crazyflie_module_patrol
python multi_dashboard_server.py
```

**Step 3: load and start Webots**

Open Webots → File → Open World → select `crazyflie_module_patrol_1_r_stat_stand.wbt`

Press the play button (▶) to start.

**Step 4: SCREENSHOT #1 — D1 (Webots + Dashboard)**

> Take this screenshot RIGHT AFTER the simulation starts, while the drone is in MANUAL mode (not yet flying, or just hovering at the start). Arrange your screen so:
> - Webots 3D view is visible on the right (showing the drone in the room)
> - The Drone Dashboard window is visible on the left
> - Capture BOTH in one screensho
>
> Save as: `lab1/report/figures/webots_D_1p95.png`  
> This goes into D1 of the report.

**Step 5: prepare and run the script**

The script is read from the results folder automatically when the simulation starts. Before pressing Ctrl+X, **edit the script file** at:
```
results/STATIC_STAND_yolo26n_alt1.95/cf1/STATIC_STAND_yolo26n_alt1.95__cf1__MODE_SCRIPT_patrol.csv
```
(This folder is created automatically on first run. If it doesn't exist yet, start the simulation first, let the drone hover for a second, then stop — the folder will be created. Then write your script CSV there.)

Press **Ctrl+X** in the Webots window to start Script mode. The drone will start executing the script automatically.

**Progressive script strategy** (edit the script CSV before starting, or paste it when prompted):
```
# mode, track, loops, speed
WALL,WALL,2,0.5
TRACK,LEFT,1,0.5
TRACK,MEAN,1,0.5
GEOM,LEFT,1,0.6
GEOM,MEAN,1,0.6
GEOM,MEAN,1,0.7
GEOM,MEAN,2,0.8
```

**Step 6: monitor and optimize**

Watch the Dashboard. Each time a loop completes, a row is added to `loops.csv`. The script runs sequentially — it cannot be optimized mid-run.

After the script finishes, check `loops.csv`. The row with the smallest `lap_duration` is your best result. 

To try a faster script: reset the simulation (Webots → restart), edit the script file, run again. Keep trying until you're satisfied with the minimum lap time.

**Step 7: SCREENSHOT #2 — HUD final state (for D2)**

> When the **best loop** completes (the one with minimum lap_duration), immediately take a screenshot of the **Drone Dashboard HUD window** only.
> - The HUD should show the camera feed with detection overlays, occupancy map, and loop stats
> - Take it right at the moment loop completion is shown (the counter just incremented)
>
> Save as: `lab1/report/figures/HUD_D_1p95.png`  
> This goes into D2 of the report.

**Step 8: collect results**

From `results/STATIC_STAND_yolo26n_alt1.95/cf1/` copy:
- `*__loops.csv` — lap data for the table in D2
- `*__MODE_SCRIPT_patrol.csv` — the script content for D2

---

### DISCIPLINE S — Super-G — altitude 1.65 m

**Step 1:** In `parameters_tunable.py`:
```python
FLYING_ALTITUDE = 1.65
```

**Step 2:** Restart dashboard server (Ctrl+C, then `python multi_dashboard_server.py` again).

**Step 3:** Reset and restart Webots simulation.

**Step 4:** Use the same script strategy, but note that S is slightly more constrained than D (narrower course at lower altitude). Start with:
```
# mode, track, loops, speed
WALL,WALL,2,0.5
TRACK,LEFT,1,0.5
TRACK,MEAN,1,0.5
GEOM,LEFT,1,0.5
GEOM,MEAN,1,0.5
GEOM,MEAN,1,0.6
GEOM,MEAN,2,0.6
```

**Step 5: SCREENSHOT — HUD final state (for D3)**

> Same as D2 screenshot: take it when the best loop finishes in the Dashboard HUD.
>
> Save as: `lab1/report/figures/HUD_S_1p65.png`

**Step 6:** Collect from `results/STATIC_STAND_yolo26n_alt1.65/cf1/`:
- `*__loops.csv`
- `*__MODE_SCRIPT_patrol.csv`

---

### DISCIPLINE G — Giant Slalom — altitude 1.25 m

**Step 1:**
```python
FLYING_ALTITUDE = 1.25
```

**Step 2:** Restart dashboard server.

**Step 3:** Reset and restart Webots.

**Step 4:** G is a medium difficulty. The course is narrower. Use a conservative script:
```
# mode, track, loops, speed
WALL,WALL,2,0.5
TRACK,LEFT,1,0.5
TRACK,MEAN,1,0.5
GEOM,LEFT,1,0.5
GEOM,MEAN,2,0.5
GEOM,MEAN,1,0.6
```

**Step 5: SCREENSHOT — HUD final state (for D4)**
> Save as: `lab1/report/figures/HUD_G_1p25.png`

**Step 6:** Collect from `results/STATIC_STAND_yolo26n_alt1.25/cf1/`:
- `*__loops.csv`
- `*__MODE_SCRIPT_patrol.csv`

---

### DISCIPLINE SL — Slalom — altitude 0.15 m

**This is the hardest.** At 0.15 m the drone is nearly on the floor. The occupancy grid will be unreliable and TRACK/GEOM modes may not stabilize. You may only get WALL mode loops working.

**Step 1:**
```python
FLYING_ALTITUDE = 0.15
```

**Step 2:** Restart dashboard server.

**Step 3:** Reset and restart Webots.

**Step 4:** Start with just WALL mode:
```
# mode, track, loops, speed
WALL,WALL,2,0.5
```
If WALL succeeds, try adding TRACK. Do NOT attempt GEOM at 0.15 m without TRACK working first.

**Step 5: SCREENSHOT — HUD final state (for D5)**
> Save as: `lab1/report/figures/HUD_SL_0p15.png`

**Step 6:** Collect from `results/STATIC_STAND_yolo26n_alt0.15/cf1/`:
- `*__loops.csv`
- `*__MODE_SCRIPT_patrol.csv`

---

## After all runs: update the report

Edit `lab1/report/report_lab1.tex`. For each discipline:

1. **Variant table** (line ~72): change to your correct values
   ```
   0.15 & 1.25 & 1.65 & 1.95 & SL0.15_G1.25_S1.65_D1.95 & ТВ-51 & Мєшков Андрій Ігорович
   ```

2. **All section headings** that say "2.10 m", "1.60 m", "1.20 m", "0.20 m" → change to **1.95**, **1.65**, **1.25**, **0.15**

3. **Script filename** in each deliverable → update with the new altitude in the filename (e.g., `alt1.95`)

4. **Script content** (verbatim block) → paste from your actual `*__MODE_SCRIPT_patrol.csv`

5. **Table rows** for each discipline → paste rows from `*__loops.csv`. Format:
   ```
   id & mode & track & speed & loop_start & loop_finish & lap_duration \\
   ```
   Bold the row with the smallest `lap_duration`.

6. **Scatter plot data** → copy `loop_finish` and `lap_duration` from each row of `loops.csv`. Label format: `id_MODE_TRACK_speed`

7. **Figure references** → update to your new filenames (e.g., `HUD_D_1p95.png`)

8. **Combined plot** → update all 4 discipline legends to show your altitudes (1.95, 1.65, 1.25, 0.15)

9. **Discussion and Conclusions** → update all altitude references from 2.10/1.60/1.20/0.20 to 1.95/1.65/1.25/0.15

---

## Summary of screenshots to take

| # | When | What | Filename | Used in |
|---|---|---|---|---|
| 1 | D run, right after start | Full screen: Webots (right) + Dashboard (left) | `webots_D_1p95.png` | D1 |
| 2 | D run, when best loop finishes | Dashboard HUD window only | `HUD_D_1p95.png` | D2 |
| 3 | S run, when best loop finishes | Dashboard HUD window only | `HUD_S_1p65.png` | D3 |
| 4 | G run, when best loop finishes | Dashboard HUD window only | `HUD_G_1p25.png` | D4 |
| 5 | SL run, when best loop finishes | Dashboard HUD window only | `HUD_SL_0p15.png` | D5 |

**HUD screenshot tip:** the best moment is right after the loop counter increments and before you stop the simulation. The HUD shows the camera feed with detections, the occupancy/heatmap, and the current loop stats in the corner.

---

## Quick reference: key bindings in Webots (Ctrl+key)

All mode switches require holding **Ctrl** first:

| Keys | Action |
|---|---|
| **Ctrl+X** | Start Script mode (runs the script CSV automatically) |
| **Ctrl+A** | Wall Follow mode |
| **Ctrl+T** | Track mode |
| **Ctrl+F** | Fast mode |
| **Ctrl+G** | Geom mode |
| **Ctrl+D** | Manual mode |
| **Ctrl+V** | Toggle object detection on/off |
| **Arrow keys** | Manual flight (forward/back/strafe) |
| **Ctrl+W / Ctrl+S** | Increase / decrease altitude |
| **Ctrl+Q / Ctrl+E** | Yaw left / right |
