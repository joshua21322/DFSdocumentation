"""DFS Visualizer - the real dfs() runs under sys.settrace; every recorded
step is a line Python actually executed, so code highlighting is genuine."""
import csv, inspect, math, re, sys
import tkinter as tk
from tkinter import filedialog, messagebox

# ---------------- 1. The algorithm (this exact text is shown in the UI) ----
def dfs(graph, start):
    visited = set()
    stack = [start]
    order = []
    while stack:
        node = stack.pop()
        if node in visited:
            continue
        visited.add(node)
        order.append(node)
        for nb in reversed(graph[node]):
            if nb not in visited:
                stack.append(nb)
    return order

# ---------------- 2. Execution engine: record real execution --------------
def record(graph, start):
    """Run dfs() once under a tracer; return one snapshot per executed line."""
    code, events = dfs.__code__, []
    def tracer(frame, event, arg):
        if frame.f_code is not code:
            return None
        if event == "line":
            loc = frame.f_locals
            events.append({
                "line": frame.f_lineno - code.co_firstlineno + 1,
                "visited": set(loc.get("visited", ())),
                "stack": list(loc.get("stack", [])),
                "order": list(loc.get("order", [])),
                "node": loc.get("node"), "nb": loc.get("nb")})
        return tracer
    sys.settrace(tracer)
    try:
        result = dfs(graph, start)
    finally:
        sys.settrace(None)
    return events, result

def explain(e):
    """Student-friendly text for the line about to run (state is BEFORE it)."""
    ln, st = e["line"], e["stack"]
    node, nb = e["node"], e["nb"]
    text = {
     2: "Create an empty set to remember which nodes were visited.",
     3: f"Put the start node {st[0] if st else ''} on the stack.",
     4: "Create an empty list that will record the visiting order.",
     5: f"Stack is {st if st else 'empty'}. " + ("It has items, so keep going." if st else "Empty: the traversal is finished."),
     6: f"Pop the top of the stack ({st[-1] if st else '?'}). It is the next node to explore.",
     7: f"Has {node} been visited already?",
     8: f"Yes, {node} was already visited, so skip it.",
     9: f"First time at {node}: mark it as visited.",
     10: f"Add {node} to the visiting order.",
     11: f"Look at the neighbors of {node}. They are pushed in reverse so the smallest label is popped first.",
     12: f"Is neighbor {nb} still unvisited?",
     13: f"{nb} is unvisited, so push it on the stack. DFS will explore it later (deeper first).",
     14: f"Stack is empty. DFS order: {' -> '.join(e['order'])}"}
    return text.get(ln, "")

# ---------------- 3. Graph input helpers -----------------------------------
def parse_edges(pairs):
    """pairs: list of (u, v). Returns adjacency dict (undirected, sorted)."""
    if not pairs:
        raise ValueError("No edges found.")
    g = {}
    for u, v in pairs:
        if not u or not v:
            raise ValueError("Every edge needs two non-empty node names.")
        g.setdefault(u, set()).add(v)
        g.setdefault(v, set()).add(u)
    return {k: sorted(s) for k, s in sorted(g.items())}

def parse_text(text):
    pairs = []
    for part in text.split(","):
        bits = [b.strip() for b in part.split("-")]
        if len(bits) != 2:
            raise ValueError(f"Bad edge '{part.strip()}'. Use the form A-B, A-C")
        pairs.append(tuple(bits))
    return parse_edges(pairs)

def read_csv(path):
    pairs = []
    with open(path, newline="") as f:
        for i, row in enumerate(csv.reader(f), 1):
            row = [c.strip() for c in row if c.strip() != ""]
            if not row or (i == 1 and [c.lower() for c in row] == ["source", "target"]):
                continue
            if len(row) != 2:
                raise ValueError(f"Line {i}: expected 'node,node'.")
            pairs.append(tuple(row))
    return parse_edges(pairs)

# ---------------- 4. GUI ----------------------------------------------------
BG, SEC, PANEL = "#0B1120", "#111827", "#172033"
BLUE, CYAN, GREEN, AMBER, RED = "#3B82F6", "#06B6D4", "#22C55E", "#F59E0B", "#EF4444"
TXT, DIM = "#F8FAFC", "#94A3B8"
INFO = """TRAVEL ITINERARY DEMO\nRoute: A Starting Point → B Barbershop (haircut) → C Mall (buy a T-shirt) → D Grocery Store (buy groceries) → E Home.\nThe Start button animates the DFS traversal across all five connected nodes.\n\nDEPTH FIRST SEARCH (DFS)
Definition: DFS explores a graph by going as deep as possible along one path before backing up. It uses a stack (or recursion).
Solves: reachability, connected components, cycle detection, topological sort, maze solving.

Example itinerary (A-B, B-C, C-D, D-E): A Starting Point → B Barbershop → C Mall → D Grocery Store → E Home. DFS follows the connected route from A to E.

Complexity (adjacency list, graph with V nodes, E edges):
  Best / Average / Worst: O(V + E) when the whole graph is traversed. Every node is visited once and every edge looked at a constant number of times.
  The 'cases' differ in E: a tree has E = V-1 (least work), a complete graph has E = V(V-1)/2 = O(V^2) (most work).
  Space: O(V) for the visited set and stack.
Applications: web crawling, maze solving, dependency resolution, finding connected components, puzzle solving.
Advantages: simple, low memory on deep sparse graphs, basis for many algorithms.
Disadvantages: does not find shortest paths; a path graph makes the stack deep; recursive versions can overflow."""

class App:
    def __init__(self, root):
        self.root, self.events, self.idx, self.playing, self.done_shown = root, [], 0, False, False
        self.graph, self.pos = {}, {}
        self.car_t = 0.0
        self.car_animating = False
        self.car_from = "A"
        self.car_to = "A"
        self.car_after_id = None
        root.title("Animated Travel Itinerary - DFS Visualizer"); root.configure(bg=BG); root.geometry("1320x820"); root.minsize(1080, 700)
        self.build_ui()
        self.load_graph(parse_text("A-B, B-C, C-D, D-E"), "A")

    def build_ui(self):
        r = self.root
        h = tk.Frame(r, bg=SEC); h.pack(fill="x")
        tk.Label(h, text="◈ Animated Travel Itinerary", font=("Segoe UI", 16, "bold"), bg=SEC, fg=TXT).pack(side="left", padx=14, pady=8)
        tk.Label(h, text="Animated route: A Starting Point → B Barbershop → C Mall → D Grocery Store → E Home", bg=SEC, fg=DIM).pack(side="left")
        self.btn(h, "Algorithm Info", self.show_info, BLUE).pack(side="right", padx=14)
        inp = tk.Frame(r, bg=BG); inp.pack(fill="x", padx=12, pady=6)
        tk.Label(inp, text="Edges", bg=BG, fg=DIM).pack(side="left")
        self.e_edges = tk.Entry(inp, width=44, bg=PANEL, fg=TXT, insertbackground=TXT, relief="flat"); self.e_edges.pack(side="left", padx=6, ipady=4)
        self.e_edges.insert(0, "A-B, B-C, C-D, D-E")
        tk.Label(inp, text="Start", bg=BG, fg=DIM).pack(side="left")
        self.e_start = tk.Entry(inp, width=5, bg=PANEL, fg=TXT, insertbackground=TXT, relief="flat"); self.e_start.pack(side="left", padx=6, ipady=4)
        self.e_start.insert(0, "A")
        self.btn(inp, "Apply", self.apply_input, CYAN).pack(side="left", padx=4)
        self.btn(inp, "Load CSV", self.load_csv, PANEL).pack(side="left", padx=4)
        ctl = tk.Frame(r, bg=BG); ctl.pack(fill="x", padx=12, pady=2)
        for text, cmd, col in [("Start", self.start, GREEN), ("Pause", self.pause, AMBER), ("Resume", self.resume, BLUE),
                               ("Reset", self.reset, RED), ("◀ Previous", self.prev, PANEL), ("Next ▶", self.next, PANEL)]:
            self.btn(ctl, text, cmd, col).pack(side="left", padx=3)
        tk.Label(ctl, text="Delay (ms)", bg=BG, fg=DIM).pack(side="left", padx=(16, 4))
        self.speed = tk.Scale(ctl, from_=100, to=1500, orient="horizontal", length=180, bg=BG, fg=TXT, highlightthickness=0, troughcolor=PANEL)
        self.speed.set(450); self.speed.pack(side="left")
        body = tk.Frame(r, bg=BG); body.pack(fill="both", expand=True, padx=12, pady=6)
        body.columnconfigure(0, weight=4); body.columnconfigure(1, weight=2); body.rowconfigure(0, weight=4); body.rowconfigure(1, weight=1)
        self.canvas = tk.Canvas(body, bg=PANEL, highlightthickness=1, highlightbackground="#26334d")
        self.canvas.grid(row=0, column=0, sticky="nsew", padx=(0, 6), pady=(0, 6))
        self.canvas.bind("<Configure>", lambda e: self.render())
        self.code = tk.Text(body, bg=SEC, fg=TXT, font=("Consolas", 11), relief="flat", width=44, wrap="none", cursor="arrow")
        self.code.grid(row=0, column=1, sticky="nsew", pady=(0, 6))
        self.fill_code()
        self.expl = tk.Label(body, bg=PANEL, fg=TXT, font=("Segoe UI", 12), wraplength=620, justify="left", anchor="nw", padx=12, pady=10)
        self.expl.grid(row=1, column=0, sticky="nsew", padx=(0, 6))
        self.stats = tk.Label(body, bg=PANEL, fg=TXT, font=("Consolas", 10), justify="left", anchor="nw", padx=12, pady=10)
        self.stats.grid(row=1, column=1, sticky="nsew")

    def btn(self, parent, text, cmd, color):
        return tk.Button(parent, text=text, command=cmd, bg=color, fg=TXT, relief="flat", activebackground=color, padx=10, pady=4, cursor="hand2")

    def fill_code(self):
        src = inspect.getsource(dfs).rstrip().split("\n")
        self.code.config(state="normal"); self.code.delete("1.0", "end")
        for i, line in enumerate(src, 1):
            self.code.insert("end", f"{i:>2}  {line}\n")
        self.code.tag_configure("kw", foreground=CYAN)
        for i, line in enumerate(src, 1):
            for m in re.finditer(r"\b(def|while|if|continue|for|in|not|return)\b", line):
                self.code.tag_add("kw", f"{i}.{m.start()+4}", f"{i}.{m.end()+4}")
        self.code.tag_configure("cur", background="#1D4ED8", foreground="white")
        self.code.tag_raise("cur"); self.code.config(state="disabled")

    # ---- data ----
    def load_graph(self, graph, start):
        if start not in graph:
            raise ValueError(f"Start node '{start}' is not in the graph.")
        self.pause(); self.graph = graph
        self.events, self.result = record(graph, start)
        self.start_node, self.idx, self.done_shown = start, 0, False
        names = list(graph)
        self.angles = {n: 2 * math.pi * i / len(names) - math.pi / 2 for i, n in enumerate(names)}
        self.render()

    def apply_input(self):
        try:
            self.load_graph(parse_text(self.e_edges.get()), self.e_start.get().strip())
        except ValueError as ex:
            messagebox.showerror("Invalid input", str(ex))

    def load_csv(self):
        path = filedialog.askopenfilename(filetypes=[("CSV files", "*.csv")])
        if not path: return
        try:
            g = read_csv(path)
            start = self.e_start.get().strip()
            if start not in g: start = next(iter(g))
            self.e_start.delete(0, "end"); self.e_start.insert(0, start)
            self.e_edges.delete(0, "end")
            self.e_edges.insert(0, ", ".join(f"{u}-{v}" for u in g for v in g[u] if u < v))
            self.load_graph(g, start)
        except (OSError, ValueError, csv.Error) as ex:
            messagebox.showerror("CSV error", str(ex))

    # ---- controls ----
    def start(self):
        self.idx, self.done_shown, self.playing = 0, False, True
        self.car_t = 0.0; self.car_animating = False; self.car_from = self.car_to = self.start_node
        self.render(); self.tick_later()
    def pause(self): self.playing = False
    def resume(self):
        if not self.playing and self.idx < len(self.events) - 1:
            self.playing = True; self.tick_later()
    def reset(self):
        self.playing, self.idx, self.done_shown = False, 0, False
        self.car_t = 0.0; self.car_animating = False; self.car_from = self.car_to = self.start_node
        self.render()
    def next(self): self.playing = False; self.step(1)
    def prev(self): self.playing = False; self.step(-1)
    def step(self, d):
        self.idx = max(0, min(len(self.events) - 1, self.idx + d)); self.render()
    def tick_later(self): self.root.after(max(90, self.speed.get()), self.tick)
    def tick(self):
        if not self.playing: return
        if self.idx < len(self.events) - 1:
            self.idx += 1; self.render(); self.tick_later()
        else:
            self.playing = False; self.render()
            messagebox.showinfo("Done", "DFS complete.\nOrder: " + " -> ".join(self.result))
    def show_info(self):
        w = tk.Toplevel(self.root); w.title("Algorithm Information"); w.configure(bg=SEC)
        t = tk.Text(w, wrap="word", bg=SEC, fg=TXT, font=("Segoe UI", 11), width=90, height=26, relief="flat", padx=12, pady=12)
        t.insert("1.0", INFO + "\n\nPython code:\n\n" + inspect.getsource(dfs)); t.config(state="disabled"); t.pack()

    # ---- drawing: animated itinerary map + DFS code trace ----
    def render(self):
        c = self.canvas; c.delete("all")
        if not self.events: return
        e = self.events[self.idx]
        W, H = max(c.winfo_width(), 200), max(c.winfo_height(), 200)
        # Destination layout: road-style route across the map canvas.
        names = list(self.graph)
        y_top, y_bottom = H * 0.34, H * 0.66
        coords = [(W*0.10, y_bottom), (W*0.30, y_top), (W*0.50, y_bottom), (W*0.70, y_top), (W*0.90, y_bottom)]
        P = {n: coords[i % len(coords)] for i, n in enumerate(names)}
        dest = {
            "A": ("📍", "STARTING POINT", "Begin your journey"),
            "B": ("💈", "BARBERSHOP", "Get a haircut"),
            "C": ("🛍", "MALL", "Buy a T-shirt"),
            "D": ("🛒", "GROCERY STORE", "Buy groceries"),
            "E": ("🏠", "HOME", "Return home")
        }
        # Decorative map background / grid
        c.create_rectangle(0, 0, W, H, fill="#0d1728", outline="")
        for x in range(0, W, 42):
            c.create_line(x, 0, x, H, fill="#132239", width=1)
        for y in range(0, H, 42):
            c.create_line(0, y, W, y, fill="#132239", width=1)
        c.create_text(W/2, 28, text="YOUR TRAVEL ROUTE", fill="#dbeafe", font=("Segoe UI", 15, "bold"))
        c.create_text(W/2, 50, text="Animated journey • destination sequence", fill="#7890b3", font=("Segoe UI", 9))
        # Draw road with dark outline then lighter dashed center line
        route_pairs = list(zip(names[:-1], names[1:]))
        for u, v in route_pairs:
            c.create_line(*P[u], *P[v], fill="#263b57", width=22, capstyle="round", joinstyle="round")
            c.create_line(*P[u], *P[v], fill="#71839c", width=2, dash=(8, 9))
        # Route completion from visited node sequence
        visited_order = e["order"]
        for i in range(max(0, len(visited_order)-1)):
            u, v = visited_order[i], visited_order[i+1]
            if u in P and v in P:
                c.create_line(*P[u], *P[v], fill=GREEN, width=7, capstyle="round")
        # Current DFS node and traversal state
        current = e["node"] if e["node"] in P else (visited_order[-1] if visited_order else self.start_node)
        if current not in P: current = self.start_node
        # Nodes with visited/current/queued color states
        onstack = set(e["stack"])
        for i, n in enumerate(names):
            x, y = P[n]
            icon, title, subtitle = dest.get(n, ("📍", n, "Destination"))
            is_current = n == current
            is_visited = n in e["visited"]
            fill = GREEN if is_visited else (AMBER if n in onstack else "#344761")
            if is_current: fill = BLUE
            # pulse-like double ring, driven by step index
            pulse = 4 + (self.idx % 3) * 2 if is_current else 0
            if is_current:
                c.create_oval(x-42-pulse, y-42-pulse, x+42+pulse, y+42+pulse, outline="#60a5fa", width=2)
            c.create_oval(x-40, y-40, x+40, y+40, fill=fill, outline="#e5f2ff" if n == self.start_node else "#5f7593", width=2)
            c.create_text(x, y-9, text=icon, fill="white", font=("Segoe UI Emoji", 20))
            c.create_text(x, y+18, text=chr(65+i), fill="#f8fafc", font=("Segoe UI", 11, "bold"))
            c.create_text(x, y+58, text=title, fill="#e7f0ff", font=("Segoe UI", 10, "bold"))
            c.create_text(x, y+76, text=subtitle, fill="#91a7c5", font=("Segoe UI", 9))
            # status tags
            tag = "VISITED" if is_visited else ("CURRENT" if is_current else "UP NEXT")
            c.create_text(x, y+96, text=tag, fill=GREEN if is_visited else (CYAN if is_current else DIM), font=("Segoe UI", 8, "bold"))
        # Car marker smoothly interpolates along the itinerary as trace steps advance.
        route_nodes = names if names else [self.start_node]
        overall = self.idx / max(1, len(self.events) - 1) * max(0, len(route_nodes) - 1)
        segment = min(int(overall), max(0, len(route_nodes) - 2))
        frac = overall - segment if len(route_nodes) > 1 else 0.0
        if overall >= max(0, len(route_nodes) - 1): frac = 1.0
        if len(route_nodes) > 1:
            n1, n2 = route_nodes[segment], route_nodes[min(segment + 1, len(route_nodes) - 1)]
            x1, y1 = P[n1]; x2, y2 = P[n2]
            car_x, car_y = x1 + (x2-x1)*frac, y1 + (y2-y1)*frac
        else:
            car_x, car_y = P[route_nodes[0]]
        # Small offset makes the car visible above the road line.
        c.create_oval(car_x-19, car_y-19, car_x+19, car_y+19, fill="#fbbf24", outline="#fff7d6", width=2)
        c.create_text(car_x, car_y, text="🚗", font=("Segoe UI Emoji", 15))
        # Journey footer summary
        sequence = "  →  ".join(dest.get(n, ("", n, ""))[1] for n in names)
        c.create_text(W/2, H-28, text=sequence, fill="#c8d8ee", font=("Segoe UI", 9, "bold"))
        # legend
        c.create_rectangle(12, 12, 24, 24, fill=BLUE, outline="")
        c.create_text(31, 18, text="Current", anchor="w", fill=DIM, font=("Segoe UI", 9))
        c.create_rectangle(91, 12, 103, 24, fill=GREEN, outline="")
        c.create_text(110, 18, text="Visited", anchor="w", fill=DIM, font=("Segoe UI", 9))
        c.create_rectangle(168, 12, 180, 24, fill=AMBER, outline="")
        c.create_text(187, 18, text="On stack", anchor="w", fill=DIM, font=("Segoe UI", 9))
        # Genuine executed-line highlighting
        self.code.config(state="normal"); self.code.tag_remove("cur", "1.0", "end")
        self.code.tag_add("cur", f"{e['line']}.0", f"{e['line']}.end+1c"); self.code.see(f"{e['line']}.0"); self.code.config(state="disabled")
        self.expl.config(text="STEP EXPLANATION\n\n" + explain(e))
        done = self.idx == len(self.events) - 1
        pushes = sum(1 for x in self.events[:self.idx] if x["line"] == 13) + (1 if self.idx >= 2 else 0)
        pops = sum(1 for x in self.events[:self.idx] if x["line"] == 6)
        status = "Finished" if done else ("Running" if self.playing else "Paused / Ready")
        destination = dest.get(current, ("", current, ""))[1]
        self.stats.config(text=(f"TRAVEL STATUS\nDestination: {destination}\nStep: {self.idx+1} / {len(self.events)}\nStatus: {status}\n\n"
            f"Visited: {len(e['visited'])} / {len(self.graph)}\nStack: {e['stack']}\nOrder: {' → '.join(e['order'])}\n\n"
            f"Trip: A Starting Point → B Barbershop → C Mall → D Grocery → E Home"))

if __name__ == "__main__":
    root = tk.Tk(); App(root); root.mainloop()
