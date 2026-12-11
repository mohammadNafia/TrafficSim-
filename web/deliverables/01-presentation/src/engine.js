/* TrafficSim engine — a line-by-line JavaScript port of the original Python modules
   (traffic_light.py, street.py, vehicle.py, side.py, crossroad.py, city.py, shortest_path.py),
   used only to drive the interactive demos in this deck. Same rules, same iteration order:
   crossroads row by row, lights N→E→S→W, Dijkstra with a binary heap ordered by (distance, x, y). */
var TS = (function () {
  "use strict";
  var SIDES = ["N", "E", "S", "W"];                       // side.py: Side enum order
  var STEPS = { N: [0, -1], E: [1, 0], S: [0, 1], W: [-1, 0] };
  var OPPOSITE = { N: "S", S: "N", E: "W", W: "E" };
  var DUR = { G: 3, Y: 1, R: 5 };                          // traffic_light.py:22-24
  var NEXT = { G: "Y", Y: "R", R: "G" };

  function key(p) { return p[0] + "," + p[1]; }
  function same(a, b) { return a[0] === b[0] && a[1] === b[1]; }
  function fmt(p) { return "(" + p[0] + "," + p[1] + ")"; }
  function stepFrom(p, side) { var d = STEPS[side]; return [p[0] + d[0], p[1] + d[1]]; }
  function isNS(side) { return side === "N" || side === "S"; }
  function directionTowards(start, target) {             // side.py: x first, then y
    if (target[0] > start[0]) return "E";
    if (target[0] < start[0]) return "W";
    if (target[1] > start[1]) return "S";
    return "N";
  }

  /* ---- traffic_light.py ---- */
  function TrafficLight(state, flow, queueCapacity, minutesAlready) {
    this.state = state; this.flow = flow; this.queueCapacity = queueCapacity;
    this.minutesInState = minutesAlready || 0; this.queue = [];
  }
  TrafficLight.prototype.tick = function () {
    this.minutesInState += 1;
    if (this.minutesInState > DUR[this.state]) { this.state = NEXT[this.state]; this.minutesInState = 1; }
  };
  TrafficLight.prototype.releaseLimit = function () {
    if (this.state === "G") return this.flow;
    if (this.state === "Y") return Math.floor(this.flow / 2);
    return 0;
  };
  TrafficLight.prototype.isQueueFull = function () { return this.queue.length >= this.queueCapacity; };
  TrafficLight.prototype.addToQueue = function (v) {
    if (this.isQueueFull()) return false;
    if (v.priority) this.queue.unshift(v); else this.queue.push(v);   // insert(0, …) vs append
    return true;
  };

  /* ---- street.py ---- */
  function Street(start, end, travelTime, capacity) {
    this.start = start; this.end = end; this.travelTime = travelTime; this.capacity = capacity;
    this.closed = false; this.items = [];                  // {vehicle, minutesLeft}
  }
  Street.prototype.load = function () { return this.items.length; };
  Street.prototype.isFull = function () { return this.items.length >= this.capacity; };
  Street.prototype.canEnter = function () { return !this.closed && !this.isFull(); };
  Street.prototype.enter = function (v) {
    if (!this.canEnter()) return false;
    this.items.push({ vehicle: v, minutesLeft: this.travelTime }); return true;
  };
  Street.prototype.advance = function () {
    this.items.forEach(function (it) { if (it.minutesLeft > 0) it.minutesLeft -= 1; });
  };
  Street.prototype.firstFinished = function () {
    return this.items.length && this.items[0].minutesLeft === 0 ? this.items[0].vehicle : null;
  };
  Street.prototype.removeFirst = function () { return this.items.shift().vehicle; };
  Street.prototype.minutesLeftFor = function (v) {
    for (var i = 0; i < this.items.length; i++) if (this.items[i].vehicle === v) return this.items[i].minutesLeft;
    return null;
  };
  Street.prototype.name = function () { return fmt(this.start) + " → " + fmt(this.end); };

  /* ---- vehicle.py ---- */
  function Vehicle(name, start, destination, priority) {
    this.name = name; this.start = start; this.destination = destination; this.priority = !!priority;
    this.route = [start]; this.plannedPath = []; this.travelTime = 0; this.drivingTime = 0; this.waitingTime = 0;
    this.arrived = false; this.street = null; this.status = { k: "waiting" };
  }
  Vehicle.prototype.currentPosition = function () { return this.route[this.route.length - 1]; };
  Vehicle.prototype.nextStop = function () { return this.plannedPath.length ? this.plannedPath[0] : null; };
  Vehicle.prototype.tick = function (driving) {
    if (this.arrived) return;
    this.travelTime += 1;
    if (driving) this.drivingTime += 1; else this.waitingTime += 1;
  };

  /* ---- crossroad.py ---- */
  function Crossroad(position, flow, queueCapacity) {
    this.position = position; this.lights = {}; this.streetsOut = {};
    for (var i = 0; i < SIDES.length; i++) {
      var s = SIDES[i];
      this.lights[s] = isNS(s) ? new TrafficLight("G", flow, queueCapacity, 0)
                               : new TrafficLight("R", flow, queueCapacity, 1);
    }
  }
  Crossroad.prototype.tick = function () { for (var i = 0; i < 4; i++) this.lights[SIDES[i]].tick(); };
  Crossroad.prototype.waitingCount = function () {
    var n = 0; for (var i = 0; i < 4; i++) n += this.lights[SIDES[i]].queue.length; return n;
  };
  Crossroad.prototype.releaseVehicles = function (city) {
    for (var i = 0; i < 4; i++) this._releaseFromLight(SIDES[i], this.lights[SIDES[i]], city);
  };
  Crossroad.prototype._releaseFromLight = function (side, light, city) {
    var freeSlots = light.releaseLimit();
    while (light.queue.length) {
      var v = light.queue[0];
      if (freeSlots === 0 && !v.priority) {
        city.emit({ t: "held", v: v, at: this.position, side: side, colour: light.state, line: 71 }); break;
      }
      var street = this._chooseStreet(v, city);
      if (street === null) {
        city.emit({ t: "blocked", v: v, at: this.position, side: side, behind: light.queue.length - 1, line: 75 }); break;
      }
      if (street.isFull()) {
        v.status = { k: "street_full" }; city.emit({ t: "street_full", v: v, at: this.position, line: 80 }); break;
      }
      light.queue.shift();
      street.enter(v);
      v.street = street;
      v.plannedPath.shift();
      v.status = { k: "driving", street: street };
      if (freeSlots > 0) { freeSlots -= 1; city.emit({ t: "released", v: v, at: this.position, side: side, street: street, colour: light.state, line: 88 }); }
      else city.emit({ t: "priority_passed", v: v, at: this.position, side: side, street: street, colour: light.state, line: 90 });
    }
  };
  Crossroad.prototype._chooseStreet = function (v, city) {
    var next = v.nextStop();
    if (next !== null) {
      var st = this.streetsOut[directionTowards(this.position, next)];
      if (!st.closed) return st;
    }
    if (city.planRoute(v, this.position)) return this.streetsOut[directionTowards(this.position, v.nextStop())];
    v.status = { k: "no_route" };
    return null;
  };

  /* ---- binary heap ordered like Python tuples (distance, (x, y)) ---- */
  function lt(a, b) { return a[0] !== b[0] ? a[0] < b[0] : a[1] !== b[1] ? a[1] < b[1] : a[2] < b[2]; }
  function Heap() { this.a = []; }
  Heap.prototype.push = function (x) {
    var a = this.a; a.push(x); var i = a.length - 1;
    while (i > 0) { var p = (i - 1) >> 1; if (lt(a[i], a[p])) { var t = a[i]; a[i] = a[p]; a[p] = t; i = p; } else break; }
  };
  Heap.prototype.pop = function () {
    var a = this.a, top = a[0], last = a.pop();
    if (a.length) {
      a[0] = last; var i = 0;
      for (;;) {
        var l = 2 * i + 1, r = l + 1, m = i;
        if (l < a.length && lt(a[l], a[m])) m = l;
        if (r < a.length && lt(a[r], a[m])) m = r;
        if (m === i) break; var t = a[i]; a[i] = a[m]; a[m] = t; i = m;
      }
    }
    return top;
  };
  Heap.prototype.size = function () { return this.a.length; };
  Heap.prototype.sorted = function () { return this.a.slice().sort(function (x, y) { return lt(x, y) ? -1 : lt(y, x) ? 1 : 0; }); };

  /* ---- shortest_path.py (optional trace callback for the step-by-step demo) ---- */
  function findShortestPath(city, start, goal, trace) {
    var distances = {}; distances[key(start)] = 0;
    var previous = {}, visited = {};
    var toVisit = new Heap(); toVisit.push([0, start[0], start[1]]);
    function snap(ev) {
      if (!trace) return;
      var v = {}; for (var k in visited) v[k] = 1;
      var d = {}; for (var k2 in distances) d[k2] = distances[k2];
      var p = {}; for (var k3 in previous) p[k3] = previous[k3];
      ev.heap = toVisit.sorted(); ev.visited = v; ev.dist = d; ev.prev = p; trace(ev);
    }
    snap({ t: "init", line: 28 });
    while (toVisit.size()) {
      var item = toVisit.pop(), distance = item[0], position = [item[1], item[2]], pk = key(position);
      snap({ t: "pop", p: position, d: distance, line: 29 });
      if (visited[pk]) { snap({ t: "skip", p: position, d: distance, line: 31 }); continue; }
      visited[pk] = 1;
      if (pk === key(goal)) { snap({ t: "goal", p: position, d: distance, line: 35 }); break; }
      snap({ t: "visit", p: position, d: distance, line: 32 });
      var nbs = city.neighbours(position);
      for (var i = 0; i < nbs.length; i++) {
        var nb = nbs[i], street = city.getStreet(position, nb);
        if (street.closed) { snap({ t: "closed", p: position, n: nb, line: 40 }); continue; }
        var nd = distance + street.travelTime, nk = key(nb);
        if (!(nk in distances) || nd < distances[nk]) {
          distances[nk] = nd; previous[nk] = position; toVisit.push([nd, nb[0], nb[1]]);
          snap({ t: "relax", p: position, n: nb, nd: nd, line: 44 });
        } else snap({ t: "nobetter", p: position, n: nb, nd: nd, old: distances[nk], line: 43 });
      }
    }
    if (!(key(goal) in distances)) { snap({ t: "noroute", line: 48 }); return { path: [], minutes: null }; }
    var path = [goal];
    while (!same(path[path.length - 1], start)) path.push(previous[key(path[path.length - 1])]);
    path.reverse();
    snap({ t: "done", path: path, minutes: distances[key(goal)], line: 56 });
    return { path: path, minutes: distances[key(goal)] };
  }

  /* ---- city.py ---- */
  function City(width, height, opts) {
    opts = opts || {};
    this.width = width; this.height = height; this.minute = 0;
    this.crossroads = {}; this.crossList = []; this.streets = {}; this.streetList = [];
    this.vehicles = {}; this.vehicleList = []; this.events = []; this.listener = null;
    var tt = opts.travelTime || 1, cap = opts.capacity || 100, flow = opts.flow || 2, qcap = opts.queueCapacity || 50;
    for (var y = 0; y < height; y++) for (var x = 0; x < width; x++) {
      var c = new Crossroad([x, y], flow, qcap); this.crossroads[key([x, y])] = c; this.crossList.push(c);
    }
    var self = this;
    this.crossList.forEach(function (c) {
      SIDES.forEach(function (side) {
        var nb = stepFrom(c.position, side);
        if (self.isInside(nb)) {
          var st = new Street(c.position, nb, tt, cap);
          c.streetsOut[side] = st; self.streets[key(c.position) + ">" + key(nb)] = st; self.streetList.push(st);
        }
      });
    });
  }
  City.prototype.emit = function (ev) { ev.minute = this.minute; this.events.push(ev); if (this.listener) this.listener(ev); };
  City.prototype.isInside = function (p) { return p[0] >= 0 && p[0] < this.width && p[1] >= 0 && p[1] < this.height; };
  City.prototype.neighbours = function (p) {
    var self = this; return SIDES.map(function (s) { return stepFrom(p, s); }).filter(function (n) { return self.isInside(n); });
  };
  City.prototype.getCrossroad = function (p) { return this.crossroads[key(p)]; };
  City.prototype.getStreet = function (a, b) { return this.streets[key(a) + ">" + key(b)] || null; };
  City.prototype.streetsBetween = function (a, b) { return [this.getStreet(a, b), this.getStreet(b, a)]; };
  City.prototype.setRoadworks = function (a, b, closed) {
    this.streetsBetween(a, b).forEach(function (s) { s.closed = closed; });
    return this.replanAllRoutes();
  };
  City.prototype.setStreet = function (a, b, travelTime) {
    this.streetsBetween(a, b).forEach(function (s) { s.travelTime = travelTime; });
    return this.replanAllRoutes();
  };
  City.prototype.setFlow = function (flow) {
    this.crossList.forEach(function (c) { SIDES.forEach(function (s) { c.lights[s].flow = flow; }); });
  };
  City.prototype.addVehicle = function (name, start, destination, priority) {
    if (this.vehicles[name]) throw new Error("name exists");
    var v = new Vehicle(name, start, destination, priority);
    if (same(start, destination)) { v.arrived = true; this.vehicles[name] = v; this.vehicleList.push(v); return v; }
    var hasRoute = this.planRoute(v, start);
    var firstTarget = hasRoute ? v.nextStop() : destination;
    var entrySide = OPPOSITE[directionTowards(start, firstTarget)];
    if (!this.getCrossroad(start).lights[entrySide].addToQueue(v)) throw new Error("queue full");
    v.status = { k: hasRoute ? "waiting_at" : "waiting_no_route", side: entrySide };
    this.vehicles[name] = v; this.vehicleList.push(v);
    this.emit({ t: "added", v: v, at: start, side: entrySide, route: hasRoute });
    return v;
  };
  City.prototype.planRoute = function (v, position) {
    var r = findShortestPath(this, position, v.destination);
    if (!r.path.length) { v.plannedPath = []; return false; }
    v.plannedPath = r.path.slice(1); return true;
  };
  City.prototype.replanAllRoutes = function () {
    var msgs = [], self = this;
    this.activeVehicles().forEach(function (v) {
      var position = v.street ? v.street.end : v.currentPosition();
      if (same(position, v.destination)) return;
      var old = v.plannedPath.map(key).join(" ");
      if (self.planRoute(v, position)) { if (v.plannedPath.map(key).join(" ") !== old) msgs.push({ t: "new_route", v: v }); }
      else if (old) msgs.push({ t: "no_route", v: v });
    });
    return msgs;
  };
  City.prototype.activeVehicles = function () { return this.vehicleList.filter(function (v) { return !v.arrived; }); };
  City.prototype.isDriving = function (v) { return v.street ? v.street.minutesLeftFor(v) > 0 : false; };

  /* City.tick (city.py:205-224), split into its phases so the deck can show each one */
  City.prototype.phaseCount = function () {
    this.minute += 1; this.events = [];
    for (var i = 0; i < this.vehicleList.length; i++) this.vehicleList[i].tick(this.isDriving(this.vehicleList[i]));
  };
  City.prototype.phaseLights = function () { this.crossList.forEach(function (c) { c.tick(); }); };
  City.prototype.phaseStreets = function () { var self = this; this.streetList.forEach(function (s) { self._advanceStreet(s); }); };
  City.prototype.phaseRelease = function () { var self = this; this.crossList.forEach(function (c) { c.releaseVehicles(self); }); };
  City.prototype.tick = function () { this.phaseCount(); this.phaseLights(); this.phaseStreets(); this.phaseRelease(); return this.events; };
  City.prototype._advanceStreet = function (street) {
    street.advance();
    var end = this.getCrossroad(street.end), side = directionTowards(street.end, street.start), v;
    while ((v = street.firstFinished()) !== null) {
      if (same(v.destination, street.end)) {
        street.removeFirst(); v.street = null; v.route.push(street.end); v.arrived = true; v.status = { k: "arrived" };
        this.emit({ t: "arrived", v: v, at: street.end });
      } else if (end.lights[side].addToQueue(v)) {
        street.removeFirst(); v.street = null; v.route.push(street.end); v.status = { k: "waiting_at", side: side };
        this.emit({ t: "joined", v: v, at: street.end, side: side });
      } else { v.status = { k: "queue_ahead_full" }; this.emit({ t: "queue_full", v: v, at: street.end }); break; }
    }
  };

  return { City: City, findShortestPath: findShortestPath, SIDES: SIDES, OPPOSITE: OPPOSITE, DUR: DUR, NEXT: NEXT,
           TrafficLight: TrafficLight, key: key, fmt: fmt, same: same, directionTowards: directionTowards, stepFrom: stepFrom };
})();
