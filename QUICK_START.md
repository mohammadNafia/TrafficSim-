# Quick Start - TrafficSim

## 1. Run it

You need **Python 3.10 or newer**. You don't need to install anything else.

```bash
cd TrafficSim
python main.py
```

On macOS/Linux, use `python3` if `python` is not found. In a Windows console the program
joins the Arabic letters and writes them right-to-left itself (`--plain-arabic` turns this off).

## 2. Choose a language

```text
Choose a language / اختر اللغة:
  1. العربية
  2. English
Choose a number / اختر رقمًا:
```

Type `1` or `2` and press Enter. Everything after that appears in that language: menus,
questions, help, reports and error messages. Main menu option **9** changes the language
at any time.

## 3. The main menu

```text
Minute 0 | city 3 x 3 | vehicles: 0 on the way, 0 arrived

MAIN MENU
   1. Run a ready-made demo
   2. Start or configure a simulation (new city, streets, lights)
   3. Add a vehicle (choose start and destination)
   4. Close or reopen a road
   5. Advance time (make the traffic move)
   6. View the city and vehicle status
   7. View routes and travel statistics
   8. Help
   9. Change language / تغيير اللغة
  10. Advanced command mode (type commands)
   0. Exit
```

- Type the number of a choice and press Enter.
- A wrong answer is asked again, with a message that says what to type.
- **Leave an answer empty and press Enter to cancel** the current action.
- You may type Arabic digits (٠ ١ ٢ ٣ ...) as well as 0 1 2 3 ...

## 4. Your first five minutes

1. **1 → 1**: watch the "four directions" demo. Press Enter after each step.
2. **3**: add a vehicle. The program asks one question at a time:
   - a name (for example `Car1`),
   - the start crossroad (column x, then row y),
   - the destination crossroad,
   - whether it is a priority vehicle (1 = yes, 2 = no).

   Then it shows the planned route and which light the vehicle will wait at, and asks you to
   confirm.
3. **5 → 3**: run until every vehicle has arrived. Each event is printed, followed by the
   statistics.
4. **4**: close a road (choose a crossroad, then one of its roads). Vehicles are rerouted
   straight away.
5. **6**: view the map, the traffic-light queues, busy or closed streets, and every vehicle.

Coordinates: `(0,0)` is the top-left crossroad, `x` grows to the right and `y` grows
downwards.

## 5. For experienced users: commands and scripts

Main menu option **10** opens the command mode. You can also start the program directly in it:

```bash
python main.py --lang en --commands                    # type commands (help, menu, exit)
python main.py --lang ar --commands < data/test-cases.txt
```

| Command | What it does |
| ------- | ------------ |
| `add-vehicle Car1 0 0 2 2 [priority]` | add a vehicle |
| `tick [n]` / `run` | advance time / run until all vehicles have arrived |
| `status` / `stats` | city state / route and travel time per vehicle |
| `roadworks 0 1 0 2 on\|off` | close or reopen a road |
| `set-street ...` / `set-light ...` | change a road or a light |
| `path 0 0 2 2` | shortest route (Dijkstra) |
| `menu` / `exit` | back to the menus / quit |

Other start options:

- `python main.py 5 4` starts with a 5 × 4 city (up to 20 × 20).
- `--lang en` or `--lang ar` skips the language question.

## 6. Run the tests

```bash
python -m unittest -v
```
