from __future__ import annotations
# smart_building_with_garden_coffee_turf_fixed.py
from dataclasses import dataclass, field
from datetime import datetime, timezone, timedelta
from typing import Dict, List, Optional
import random
import threading
import time
import shlex
import subprocess

# -------------------------
# Helpers
# -------------------------
def now_utc() -> datetime:
    return datetime.now(timezone.utc)

def safe_parse_float(token: Optional[str], default: Optional[float] = None) -> Optional[float]:
    """
    Try to parse a float from token. Accept tokens like '5', '5.0', '5s', '5sec'.
    Return default if token is None/empty. Return None if parsing fails.
    """
    if token is None:
        return default
    token = token.strip()
    if token == "":
        return default
    cleaned = ""
    seen_digit = False
    for ch in token:
        if ch.isdigit() or ch in ".-+eE":
            cleaned += ch
            seen_digit = True
        else:
            if seen_digit:
                break
            # skip leading non-numeric (user typed 'turf 5' with wrong order)
            continue
    if cleaned == "":
        return None
    try:
        return float(cleaned)
    except ValueError:
        return None

def run_shell(command: str):
    """Run a shell command and print output (for REPL convenience)."""
    try:
        parts = shlex.split(command)
        completed = subprocess.run(parts, capture_output=True, text=True, check=False)
        out = completed.stdout.strip()
        err = completed.stderr.strip()
        if out:
            print(out)
        if err:
            print(err)
        return completed.returncode
    except FileNotFoundError:
        print("Command not found.")
        return 127
    except Exception as e:
        print("Shell error:", e)
        return 1

# -------------------------
# Basic dataclasses: Person, Room, Flat, Floor, ParkingSpot
# -------------------------
@dataclass
class Person:
    id: int
    name: str
    age: int
    phone: str
    car_plate: Optional[str] = None
    moved_in: datetime = field(default_factory=now_utc)

@dataclass
class Room:
    name: str
    floor_no: int
    flat_no: int

    @property
    def id(self) -> str:
        return f"F{self.floor_no:02d}_Flat{self.flat_no}_Room_{self.name}"

@dataclass
class Flat:
    floor_no: int
    flat_no: int
    rooms: List[Room] = field(default_factory=list)
    residents: List[Person] = field(default_factory=list)
    hvac_state: str = "OFF"

    @property
    def id(self) -> str:
        return f"F{self.floor_no:02d}-Flat{self.flat_no}"

@dataclass
class Floor:
    floor_no: int
    flats: Dict[int, Flat] = field(default_factory=dict)

@dataclass
class ParkingSpot:
    index: int
    occupied_by: Optional[str] = None

    @property
    def code(self) -> str:
        return f"P{self.index:03d}"

# -------------------------
# Garden, Coffee, Turf dataclasses
# -------------------------
@dataclass
class GardenZone:
    name: str  # "Left" or "Right"
    soil_moisture: float = 55.0   # percent
    light_level: int = 500        # lux
    irrigation_on: bool = False
    last_watered: Optional[datetime] = None

    def read_moisture(self) -> float:
        jitter = random.uniform(-1.5, 0.5)
        self.soil_moisture = max(0.0, min(100.0, round(self.soil_moisture + jitter, 1)))
        return self.soil_moisture

    def read_light(self) -> int:
        hour = now_utc().hour
        base = 600 if 6 <= hour <= 18 else 50
        self.light_level = random.randint(int(base * 0.4), int(base * 1.1))
        return self.light_level

    def irrigate(self, duration_sec: float = 5.0) -> str:
        if self.irrigation_on:
            return "Already irrigating"
        self.irrigation_on = True
        self.last_watered = now_utc()
        def finish():
            inc = random.uniform(8.0, 18.0)
            self.soil_moisture = min(100.0, round(self.soil_moisture + inc, 1))
            self.irrigation_on = False
        t = threading.Timer(duration_sec, finish)
        t.daemon = True
        t.start()
        return f"Irrigation started for {duration_sec}s on {self.name} garden"

@dataclass
class CoffeeMenuItem:
    name: str
    base_price: float

@dataclass
class CoffeeSale:
    item: str
    price: float
    ts: datetime = field(default_factory=now_utc)

@dataclass
class CoffeeShop:
    name: str = "Rooftop Coffee"
    open_hours: str = "08:00-20:00"
    machine_on: bool = False
    menu: Dict[str, CoffeeMenuItem] = field(default_factory=dict)
    sales: List[CoffeeSale] = field(default_factory=list)

    def add_menu_item(self, name: str, price: float):
        self.menu[name] = CoffeeMenuItem(name=name, base_price=price)

    def sell_item(self, name: str, price: Optional[float] = None) -> str:
        if name not in self.menu:
            return f"Menu item '{name}' not found"
        final_price = price if price is not None else self.menu[name].base_price
        sale = CoffeeSale(item=name, price=round(final_price, 2))
        self.sales.append(sale)
        return f"Sold {name} for {sale.price} at {sale.ts.isoformat()}"

    def total_revenue(self, since: Optional[datetime] = None) -> float:
        if since:
            return round(sum(s.price for s in self.sales if s.ts >= since), 2)
        return round(sum(s.price for s in self.sales), 2)

    def status(self) -> str:
        return f"{self.name}: machine_on={self.machine_on}, items={list(self.menu.keys())}, sales_total={len(self.sales)}"

@dataclass
class TurfZone:
    name: str = "RooftopTurf"
    area_sqm: float = 120.0   # size in square meters
    soil_moisture: float = 60.0  # percent
    grass_height_cm: float = 8.0  # cm
    mower_on: bool = False
    irrigation_on: bool = False
    last_mowed: Optional[datetime] = None
    last_irrigated: Optional[datetime] = None

    def read_moisture(self) -> float:
        jitter = random.uniform(-0.8, 0.4)
        self.soil_moisture = max(0.0, min(100.0, round(self.soil_moisture + jitter, 1)))
        return self.soil_moisture

    def grow_grass(self):
        growth = random.uniform(0.05, 0.25)  # cm per tick
        self.grass_height_cm = min(30.0, round(self.grass_height_cm + growth, 2))
        return self.grass_height_cm

    def irrigate(self, duration_sec: float = 5.0) -> str:
        if self.irrigation_on:
            return "Turf already irrigating"
        self.irrigation_on = True
        self.last_irrigated = now_utc()
        def finish():
            inc = random.uniform(6.0, 14.0)
            self.soil_moisture = min(100.0, round(self.soil_moisture + inc, 1))
            self.irrigation_on = False
        t = threading.Timer(duration_sec, finish)
        t.daemon = True
        t.start()
        return f"Turf irrigation started for {duration_sec}s"

    def mow(self, minutes: float = 2.0) -> str:
        if self.mower_on:
            return "Mower already running"
        self.mower_on = True
        self.last_mowed = now_utc()
        def finish_mow():
            self.grass_height_cm = max(1.5, round(self.grass_height_cm - random.uniform(4.0, 7.0), 2))
            self.soil_moisture = max(0.0, round(self.soil_moisture - random.uniform(0.5, 1.5), 1))
            self.mower_on = False
        t = threading.Timer(minutes * 60.0, finish_mow)
        t.daemon = True
        t.start()
        return f"Mower started for {minutes} minutes"

# -------------------------
# Building dataclass with gardens, coffee, turf
# -------------------------
@dataclass
class Building:
    floors: Dict[int, Floor] = field(default_factory=dict)
    parking_spots: Dict[str, ParkingSpot] = field(default_factory=dict)
    people: Dict[int, Person] = field(default_factory=dict)
    next_person_id: int = 1
    gardens: Dict[str, GardenZone] = field(default_factory=dict)
    coffee_shop: Optional[CoffeeShop] = None
    turf: Optional[TurfZone] = None
    rooftop_floor_no: int = 21  # rooftop

    @classmethod
    def create_default(cls,
                       num_floors: int = 20,
                       flats_per_floor: int = 3,
                       parking_capacity: int = 80) -> "Building":
        b = cls()
        # floors
        for f in range(1, num_floors + 1):
            floor = Floor(floor_no=f)
            for fl_no in range(1, flats_per_floor + 1):
                flat = Flat(floor_no=f, flat_no=fl_no)
                for i in range(1, 4):
                    flat.rooms.append(Room(name=f"Bed{i}", floor_no=f, flat_no=fl_no))
                flat.rooms.append(Room(name="Kitchen", floor_no=f, flat_no=fl_no))
                flat.rooms.append(Room(name="Dining", floor_no=f, flat_no=fl_no))
                flat.rooms.append(Room(name="CommonBathroom", floor_no=f, flat_no=fl_no))
                floor.flats[fl_no] = flat
            b.floors[f] = floor

        # parking
        for i in range(1, parking_capacity + 1):
            spot = ParkingSpot(index=i)
            b.parking_spots[spot.code] = spot

        # gardens
        b.gardens["Left"] = GardenZone(name="Left", soil_moisture=55.0, light_level=500)
        b.gardens["Right"] = GardenZone(name="Right", soil_moisture=55.0, light_level=500)

        # coffee shop
        cs = CoffeeShop(name="Rooftop Coffee")
        cs.add_menu_item("Espresso", 2.5)
        cs.add_menu_item("Americano", 3.0)
        cs.add_menu_item("Latte", 3.75)
        cs.add_menu_item("Tea", 2.0)
        cs.add_menu_item("Sandwich", 4.5)
        b.coffee_shop = cs

        # turf on rooftop
        b.turf = TurfZone(name="RooftopTurf", area_sqm=150.0, soil_moisture=62.0, grass_height_cm=6.5)

        # seed residents
        b.seed_people(120)

        # start background tasks for sensors, gardens, turf and coffee housekeeping
        b._start_background_tasks()

        return b

    # ---------------- people management ----------------
    def add_person(self, name: str, age: int, phone: str, car_plate: Optional[str] = None, flat_id: Optional[str] = None) -> Person:
        pid = self.next_person_id
        self.next_person_id += 1
        p = Person(id=pid, name=name, age=age, phone=phone, car_plate=car_plate)
        self.people[pid] = p
        if flat_id:
            self.assign_person_to_flat(pid, flat_id)
        return p

    def get_flat_by_id(self, flat_id: str) -> Optional[Flat]:
        try:
            floor_no = int(flat_id[1:3])
        except:
            return None
        floor = self.floors.get(floor_no)
        if not floor:
            return None
        try:
            flat_no = int(flat_id.split("-Flat")[1])
        except:
            return None
        return floor.flats.get(flat_no)

    def assign_person_to_flat(self, person_id: int, flat_id: str) -> bool:
        p = self.people.get(person_id)
        fl = self.get_flat_by_id(flat_id)
        if not p or not fl:
            return False
        for f in self.floors.values():
            for flat in f.flats.values():
                if p in flat.residents:
                    flat.residents.remove(p)
        fl.residents.append(p)
        return True

    def seed_people(self, n: int = 100) -> None:
        names = ["Alice","Bob","Carlos","Diana","Eve","Farid","Gita","Hassan","Ivy","John","Kamal","Lina","Mira","Naveed","Olga","Peter","Quinn","Ravi","Sara","Tariq","Uma","Vikram","Will","Xena","Yara","Zid"]
        flat_ids = [f"F{f.floor_no:02d}-Flat{fl_no}" for f in self.floors.values() for fl_no in f.flats.keys()]
        for i in range(n):
            name = random.choice(names) + f"_{i+1}"
            age = random.randint(18, 70)
            phone = f"+8801{random.randint(10000000,99999999)}"
            plate = None
            if random.random() < 0.3:
                plate = f"CAR{random.randint(100,999)}"
            assigned = random.choice(flat_ids) if flat_ids and random.random() < 0.8 else None
            self.add_person(name, age, phone, plate, assigned)

    # ---------------- parking ----------------
    def find_free_spot(self) -> Optional[ParkingSpot]:
        for s in self.parking_spots.values():
            if s.occupied_by is None:
                return s
        return None

    def park_car(self, plate: str) -> str:
        for s in self.parking_spots.values():
            if s.occupied_by == plate:
                return f"Car {plate} already parked at {s.code}"
        spot = self.find_free_spot()
        if not spot:
            return "Parking full"
        spot.occupied_by = plate
        return f"Parked {plate} at {spot.code}"

    def leave_car(self, plate: str) -> str:
        for s in self.parking_spots.values():
            if s.occupied_by == plate:
                s.occupied_by = None
                return f"Car {plate} left {s.code}"
        return f"Car {plate} not found"

    # ---------------- gardens ----------------
    def garden_status(self) -> Dict[str, dict]:
        return {
            name: {
                "moisture": zone.soil_moisture,
                "light": zone.light_level,
                "irrigation": zone.irrigation_on,
                "last_watered": zone.last_watered.isoformat() if zone.last_watered else None
            } for name, zone in self.gardens.items()
        }

    def irrigate_garden(self, name: str, duration_sec: float = 5.0) -> str:
        z = self.gardens.get(name)
        if not z:
            return "Garden not found"
        return z.irrigate(duration_sec)

    # ---------------- coffee shop ----------------
    def coffee_status(self) -> str:
        cs = self.coffee_shop
        if not cs:
            return "No coffee shop configured"
        return cs.status()

    def coffee_sell(self, item: str, price: Optional[float] = None) -> str:
        cs = self.coffee_shop
        if not cs:
            return "No coffee shop configured"
        return cs.sell_item(item, price)

    def coffee_report(self, since_hours: int = 24) -> str:
        cs = self.coffee_shop
        if not cs:
            return "No coffee shop configured"
        since = now_utc() - timedelta(hours=since_hours)
        recent = [s for s in cs.sales if s.ts >= since]
        total = round(sum(s.price for s in recent), 2)
        lines = [f"Sales in last {since_hours} hours: {len(recent)} items, revenue={total}"]
        for s in recent[-50:]:
            lines.append(f"- {s.ts.isoformat()} | {s.item} | {s.price}")
        return "\n".join(lines)

    # ---------------- turf ----------------
    def turf_status(self) -> Dict[str, object]:
        t = self.turf
        if not t:
            return {"error": "No turf configured"}
        return {
            "name": t.name,
            "area_sqm": t.area_sqm,
            "moisture": t.soil_moisture,
            "grass_height_cm": t.grass_height_cm,
            "mower_on": t.mower_on,
            "irrigation_on": t.irrigation_on,
            "last_mowed": t.last_mowed.isoformat() if t.last_mowed else None,
            "last_irrigated": t.last_irrigated.isoformat() if t.last_irrigated else None
        }

    def turf_irrigate(self, duration_sec: float = 5.0) -> str:
        if not self.turf:
            return "No turf configured"
        return self.turf.irrigate(duration_sec)

    def turf_mow(self, minutes: float = 2.0) -> str:
        if not self.turf:
            return "No turf configured"
        return self.turf.mow(minutes)

    def turf_set_mower(self, on: bool) -> str:
        if not self.turf:
            return "No turf configured"
        self.turf.mower_on = on
        return f"Mower set to {'ON' if on else 'OFF'}"

    # ---------------- background tasks ----------------
    def _start_background_tasks(self):
        def sensor_loop():
            while True:
                # gardens read
                for zone in self.gardens.values():
                    zone.read_moisture()
                    zone.read_light()
                    if zone.soil_moisture < 35.0 and not zone.irrigation_on:
                        zone.irrigate(duration_sec=4.0)
                # turf read/grow/auto actions
                if self.turf:
                    self.turf.read_moisture()
                    self.turf.grow_grass()
                    if self.turf.soil_moisture < 35.0 and not self.turf.irrigation_on:
                        self.turf.irrigate(duration_sec=4.0)
                    if self.turf.grass_height_cm > 18.0 and not self.turf.mower_on:
                        self.turf.mow(minutes=1.5)
                time.sleep(10)  # repeat every 10s for demo
        t = threading.Thread(target=sensor_loop, daemon=True)
        t.start()

    # ---------------- display helpers ----------------
    def summary(self) -> None:
        total_flats = sum(len(fl.flats) for fl in self.floors.values())
        total_residents = len(self.people)
        total_spots = len(self.parking_spots)
        used_spots = sum(1 for s in self.parking_spots.values() if s.occupied_by)
        print("\n===== BUILDING SUMMARY =====")
        print(f"Floors:       {len(self.floors)} + rooftop")
        print(f"Flats:        {total_flats}")
        print(f"Residents:    {total_residents}")
        print(f"Parking:      {used_spots}/{total_spots} used")
        print(f"Gardens:      {list(self.gardens.keys())}")
        print(f"Turf:         {self.turf.name if self.turf else 'None'}")
        print(f"Coffee shop:  {self.coffee_shop.name if self.coffee_shop else 'None'}")
        print(f"Time (UTC):   {now_utc().isoformat()}")
        print("============================\n")

    def show_floor(self, floor_no: int) -> None:
        floor = self.floors.get(floor_no)
        if not floor:
            print("Floor not found.")
            return
        print(f"\n===== FLOOR {floor_no} =====")
        for fl_no, fl in floor.flats.items():
            print(f"{fl.id}: rooms={len(fl.rooms)} residents={len(fl.residents)} HVAC={fl.hvac_state}")
        print("============================\n")

    def show_flat(self, flat_id: str) -> None:
        fl = self.get_flat_by_id(flat_id)
        if not fl:
            print("Flat not found")
            return
        print(f"\n===== {flat_id} =====")
        print("Rooms:")
        for r in fl.rooms:
            print(f" - {r.id}")
        print("\nResidents:")
        if not fl.residents:
            print(" (none)")
        else:
            for p in fl.residents:
                print(f" - {p.id}: {p.name} age={p.age} phone={p.phone} plate={p.car_plate or '-'} moved_in={p.moved_in.isoformat()}")
        print("============================\n")

    def show_residents(self) -> None:
        print("\n===== RESIDENTS (first 200) =====")
        for p in list(self.people.values())[:200]:
            flat_id = "Unassigned"
            for f in self.floors.values():
                for fl in f.flats.values():
                    if p in fl.residents:
                        flat_id = fl.id
                        break
            print(f"{p.id:3d} | {p.name:20s} | age:{p.age:2d} | flat:{flat_id:12s} | plate:{p.car_plate or '-'}")
        print("============================\n")

    def show_parking(self) -> None:
        used = [s for s in self.parking_spots.values() if s.occupied_by]
        print(f"\n===== PARKING ({len(used)}/{len(self.parking_spots)} used) =====")
        for s in used:
            print(f" - {s.code}: {s.occupied_by}")
        print("============================\n")

# -------------------------
# CLI
# -------------------------
HELP_TEXT = """
Commands:
  help                        Show this help
  summary                     Building & systems summary
  floor <n>                   Show floor details
  flat <flat_id>              Show flat details (e.g. F01-Flat1)
  residents                   Show residents
  park <plate>                Park a car
  leave <plate>               Car leaves parking
  parking                     Show parking status

Gardens:
  garden_status               Show garden Left/Right status
  garden_water <Left|Right> [sec]  Manually irrigate garden for sec (default 5)

Turf:
  turf_status                 Show rooftop turf status
  turf_irrigate [sec]         Manually irrigate turf (default 5s)
  turf_mow [minutes]          Start mower for minutes (default 2)
  turf_set_mower <ON|OFF>     Force mower ON/OFF

Coffee shop:
  coffee_status               Show coffee shop status & menu
  coffee_sell <item> [price]  Sell a menu item (optional override price)
  coffee_report [hours]       Show sales in last N hours (default 24)

Shell commands (prefix with !): e.g. !python --version
exit / quit                   Exit
"""

def main():
    building = Building.create_default()
    print("Smart Building Management — Gardens, Turf & Rooftop Coffee (fixed CLI)")
    print("Type 'help' to see commands.\n")

    while True:
        try:
            line = input("sbms> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye.")
            break
        if not line:
            continue

        # shell support
        if line.startswith("!"):
            cmdline = line[1:].strip()
            if cmdline:
                run_shell(cmdline)
            continue

        parts = line.split()
        cmd = parts[0].lower()
        args = parts[1:]

        if cmd in ("help", "h", "?"):
            print(HELP_TEXT)

        elif cmd == "summary":
            building.summary()

        elif cmd == "floor":
            if not args or not args[0].isdigit():
                print("Usage: floor <n>")
            else:
                building.show_floor(int(args[0]))

        elif cmd == "flat":
            if not args:
                print("Usage: flat <flat_id> (e.g. F01-Flat1)")
            else:
                building.show_flat(args[0])

        elif cmd == "residents":
            building.show_residents()

        elif cmd == "park":
            if not args:
                print("Usage: park <plate>")
            else:
                print(building.park_car(args[0]))

        elif cmd == "leave":
            if not args:
                print("Usage: leave <plate>")
            else:
                print(building.leave_car(args[0]))

        elif cmd == "parking":
            building.show_parking()

        # Garden commands
        elif cmd == "garden_status":
            status = building.garden_status()
            for name, s in status.items():
                print(f"{name} garden -> moisture={s['moisture']}% light={s['light']} lux irrigation={s['irrigation']} last_watered={s['last_watered']}")

        elif cmd == "garden_water":
            if not args:
                print("Usage: garden_water <Left|Right> [seconds]")
            else:
                zone = args[0]
                dur = None
                if len(args) > 1:
                    dur = safe_parse_float(args[1], default=None)
                    if dur is None:
                        print(f"Could not parse duration '{args[1]}'. Provide seconds as a number (e.g. 5 or 5.0).")
                        continue
                dur = dur if dur is not None else 5.0
                print(building.irrigate_garden(zone, dur))

        # Turf commands
        elif cmd == "turf_status":
            st = building.turf_status()
            if "error" in st:
                print(st["error"])
            else:
                print(f"Turf '{st['name']}' area={st['area_sqm']}sqm moisture={st['moisture']}% grass_height={st['grass_height_cm']}cm mower_on={st['mower_on']} irrigation_on={st['irrigation_on']} last_mowed={st['last_mowed']}")

        elif cmd == "turf_irrigate":
            dur = None
            if args:
                dur = safe_parse_float(args[0], default=None)
                if dur is None and len(args) > 1:
                    dur = safe_parse_float(args[1], default=None)
            if dur is None:
                # default to 5s if nothing parseable provided
                dur = 5.0
            print(building.turf_irrigate(dur))

        elif cmd == "turf_mow":
            minutes = None
            if args:
                minutes = safe_parse_float(args[0], default=None)
            minutes = minutes if minutes is not None else 2.0
            print(building.turf_mow(minutes))

        elif cmd == "turf_set_mower":
            if not args or args[0].upper() not in ("ON", "OFF"):
                print("Usage: turf_set_mower <ON|OFF>")
            else:
                state = args[0].upper() == "ON"
                print(building.turf_set_mower(state))

        # Coffee shop commands
        elif cmd == "coffee_status":
            print(building.coffee_status())

        elif cmd == "coffee_sell":
            if not args:
                print("Usage: coffee_sell <item> [price]")
            else:
                item = args[0]
                price = None
                if len(args) > 1:
                    price = safe_parse_float(args[1], default=None)
                    if price is None:
                        print(f"Could not parse price '{args[1]}'. Provide a number (e.g. 3.5).")
                        continue
                print(building.coffee_sell(item, price))

        elif cmd == "coffee_report":
            hours = None
            if args and args[0].isdigit():
                hours = int(args[0])
            hours = hours if hours is not None else 24
            print(building.coffee_report(hours))

        else:
            print("Unknown command. Type 'help' or prefix a shell command with '!' to run it.")

if __name__ == "__main__":
    main()
https://github.com/Horaira-s/Smart_Building_Management_System.git

echo "# Smart_Building_Management_System" >> README.md
git init
git add README.md
git commit -m "first commit"
git branch -M main
git remote add origin https://github.com/Horaira-s/Smart_Building_Management_System.git
git push -u origin main

git remote add origin https://

class Horaira:
    pass


github.com/Horaira-s/Smart_Building_Management_System.git
git branch -M main
git push -u origin main