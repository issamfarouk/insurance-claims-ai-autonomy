"""Write BPMN 2.0 XML, including the diagram layout, from a model described in Python.

Describe the model with a few calls, then ask for the XML:

    m = Model("Example")
    m.pool("System", "Claims system", 0, 0, 600, 200)
    m.node("start", "startEvent", "Claim reported", 80, 100, "System", event="message")
    m.node("check", "serviceTask", "Check claim\\n[L4]", 220, 100, "System", level="L4")
    m.flow("start", "check")
    xml = m.xml()

Shapes are placed by their centre, in pixels. The XML holds the process (what happens) and its
diagram interchange (DI: where every shape and arrow is drawn), so BPMN tools such as bpmn.io or
Camunda Modeler show exactly this layout. An activity with a level of automation ("L4", "L2c", ...)
is filled with the colour of that level's group.
"""
from xml.sax.saxutils import escape

NAMESPACE = "https://github.com/issamfarouk/insurance-claims-ai-autonomy"

# Default size (width, height) of each kind of shape, in pixels.
SIZES = {"task": (120, 90), "subProcess": (130, 100), "event": (36, 36), "gateway": (50, 50)}

TASK_TYPES = {"task", "userTask", "serviceTask", "businessRuleTask", "sendTask", "receiveTask",
              "manualTask", "scriptTask"}

# Fill colour of each group of levels of automation (https://doi.org/10.1007/978-3-032-13426-4_9).
GROUP_COLORS = {
    "auto": "#d9e8f7",     # L1-L2c   machine independence and notification
    "durante": "#fde3c4",  # L3-L5b   ex-durante intervention: the human monitors, takes over or vetoes
    "ante": "#e3f0cf",     # L6-L7c   ex-ante authorization: the human approves or chooses first
    "hybrid": "#eadcf6",   # L8       hybrid intelligence
    "human": "#e9e9e9",    # L9a-L12  human control
}


def group_of(level):
    """The colour group of a level such as "L4" or "L2c"."""
    n = int("".join(c for c in level if c.isdigit()))
    if n <= 2:
        return "auto"
    if n <= 5:
        return "durante"
    if n <= 7:
        return "ante"
    if n == 8:
        return "hybrid"
    return "human"


def _attr(text):
    """Escape text for an XML attribute. Line breaks become &#10;, so every parser keeps them."""
    return escape(text, {'"': "&quot;", "\n": "&#10;"})


def _name(name):
    """A name attribute, or nothing if there is no name."""
    return ' name="%s"' % _attr(name) if name else ""


def _label(bounds):
    """The position (x, y, width, height) of a label outside its shape."""
    return '<bpmndi:BPMNLabel><dc:Bounds x="%g" y="%g" width="%g" height="%g"/></bpmndi:BPMNLabel>' % tuple(bounds)


def _shape(eid, x, y, w, h, attrs="", inner=""):
    """The diagram shape of a pool, lane or node."""
    return ('    <bpmndi:BPMNShape id="%s_di" bpmnElement="%s"%s><dc:Bounds x="%g" y="%g" width="%g" '
            'height="%g"/>%s</bpmndi:BPMNShape>' % (eid, eid, attrs, x, y, w, h, inner))


class Model:
    """A BPMN collaboration: pools with lanes, flow nodes, sequence flows, message flows and notes."""

    def __init__(self, name):
        self.name = name   # part of the ids of the definitions, the collaboration and the diagram
        self.pools = []    # dicts: id, name, x, y, w, h, lanes [(id, name, y, h)], process (None if collapsed)
        self.nodes = {}    # node id -> dict with its kind, name, geometry, pool, lane, level, ...
        self.order = []    # node ids in the order they were added; the XML keeps this order
        self.seq = []      # sequence flows: (id, source, target, name, waypoints)
        self.msg = []      # message flows, the same way
        self.assoc = []    # (annotation id, id of the node it explains)
        self.labels = {}   # flow id -> label position (x, y, w, h)
        self.count = 0     # numbers the flows: Flow_1, Flow_2, ..., Msg_21, ...

    def pool(self, pid, name, x, y, w, h, lanes=None, collapsed=False):
        """Add a pool. A collapsed pool is a black box without a process. Lanes are (id, name, y, height)."""
        self.pools.append(dict(id=pid, name=name, x=x, y=y, w=w, h=h, lanes=lanes or [],
                               process=None if collapsed else "Process_" + pid))

    def node(self, nid, kind, name, cx, cy, pool, lane=None, *, event=None, level=None, w=None, h=None,
             label=None, parent=None, attached=None, interrupting=True, expanded=False):
        """Add a flow node (a task, subprocess, event or gateway) centred on (cx, cy).

        kind         the BPMN element, e.g. "userTask", "subProcess", "startEvent", "exclusiveGateway"
        event        the event definition, e.g. "message" or "escalation"
        level        the level of automation, e.g. "L4"; it sets the fill colour
        label        position (x, y, w, h) of the label of an event or gateway, which sits outside it
        parent       the expanded subprocess the node sits in
        attached     the activity a boundary event sits on; interrupting=False lets that activity go on
        expanded     draw a subprocess open, with its content inside
        """
        if kind in TASK_TYPES or kind == "subProcess":
            base = "task"
        elif "Event" in kind:
            base = "event"
        else:
            base = "gateway"
        dw, dh = SIZES["subProcess" if kind == "subProcess" else base]
        w, h = w or dw, h or dh
        self.nodes[nid] = dict(id=nid, kind=kind, name=name, x=cx - w / 2, y=cy - h / 2, w=w, h=h, cx=cx, cy=cy,
                               pool=pool, lane=lane, event=event, level=level, base=base, label=label,
                               parent=parent, attached=attached, interrupting=interrupting, expanded=expanded)
        self.order.append(nid)
        return nid

    def annotate(self, nid, text, x, y, w=None, h=None):
        """Add a text annotation with its top-left corner at (x, y), linked to node nid."""
        aid = "Ann_%s_%d" % (nid, len(self.assoc))
        w = w or max(34, 7 * len(text) + 12)
        h = h or 24
        self.nodes[aid] = dict(id=aid, kind="textAnnotation", name=text, x=x, y=y, w=w, h=h, cx=x + w / 2,
                               cy=y + h / 2, pool=self.nodes[nid]["pool"], lane=None, event=None, level=None,
                               base="annotation", label=None, parent=None, expanded=False)
        self.order.append(aid)
        self.assoc.append((aid, nid))
        return aid

    def flow(self, src, tgt, name=None, wps=None, label=None):
        """Add a sequence flow. wps are its waypoints; without them, auto_wps routes it."""
        self.count += 1
        fid = "Flow_%d" % self.count
        self.seq.append((fid, src, tgt, name, wps))
        self.labels[fid] = label

    def message(self, src, tgt, name=None, wps=None, label=None):
        """Add a message flow between two pools, or between nodes in different pools."""
        self.count += 1
        mid = "Msg_%d" % self.count
        self.msg.append((mid, src, tgt, name, wps))
        self.labels[mid] = label

    def port(self, nid, side):
        """The middle of one side of a node: "left", "right", "top" or "bottom"."""
        n = self.nodes[nid]
        return {"left": (n["x"], n["cy"]), "right": (n["x"] + n["w"], n["cy"]),
                "top": (n["cx"], n["y"]), "bottom": (n["cx"], n["y"] + n["h"])}[side]

    def auto_wps(self, src, tgt):
        """Route a flow that has no waypoints: straight, or with right-angled bends."""
        a, b = self.nodes[src], self.nodes[tgt]
        if abs(a["cy"] - b["cy"]) < 1:                       # same height: straight across
            return [self.port(src, "right"), self.port(tgt, "left")]
        if a["base"] == "gateway" and b["cx"] > a["cx"]:     # out of a gateway: down or up, then right
            s = self.port(src, "bottom" if b["cy"] > a["cy"] else "top")
            return [s, (s[0], b["cy"]), self.port(tgt, "left")]
        if b["base"] == "gateway" and b["cx"] > a["cx"]:     # into a gateway: right, then down or up
            e = self.port(tgt, "bottom" if a["cy"] > b["cy"] else "top")
            return [self.port(src, "right"), (e[0], a["cy"]), e]
        if abs(a["cx"] - b["cx"]) < 1:                       # same column: straight down or up
            return [self.port(src, "bottom" if b["cy"] > a["cy"] else "top"),
                    self.port(tgt, "top" if b["cy"] > a["cy"] else "bottom")]
        s, e = self.port(src, "right"), self.port(tgt, "left")  # otherwise: right, down or up, right
        xm = (s[0] + e[0]) / 2
        return [s, (xm, s[1]), (xm, e[1]), e]

    def xml(self):
        """The model as BPMN 2.0 XML: the collaboration, one process per open pool, and the diagram."""
        lines = ['<?xml version="1.0" encoding="UTF-8"?>',
                 '<bpmn:definitions xmlns:bpmn="http://www.omg.org/spec/BPMN/20100524/MODEL" '
                 'xmlns:bpmndi="http://www.omg.org/spec/BPMN/20100524/DI" '
                 'xmlns:dc="http://www.omg.org/spec/DD/20100524/DC" xmlns:di="http://www.omg.org/spec/DD/20100524/DI" '
                 'xmlns:color="http://www.omg.org/spec/BPMN/non-normative/color/1.0" '
                 'id="Definitions_%s" targetNamespace="%s">' % (self.name, NAMESPACE)]
        lines += self._collaboration()
        for p in self.pools:
            if p["process"]:
                lines += self._process(p)
        lines += self._diagram()
        lines.append('</bpmn:definitions>')
        return "\n".join(lines) + "\n"

    def _collaboration(self):
        """The pools as participants, and the message flows between them."""
        lines = ['  <bpmn:collaboration id="Collab_%s">' % self.name]
        for p in self.pools:
            ref = ' processRef="%s"' % p["process"] if p["process"] else ""
            lines.append('    <bpmn:participant id="%s" name="%s"%s/>' % (p["id"], _attr(p["name"]), ref))
        for mid, src, tgt, name, _ in self.msg:
            lines.append('    <bpmn:messageFlow id="%s"%s sourceRef="%s" targetRef="%s"/>' % (mid, _name(name), src, tgt))
        lines.append('  </bpmn:collaboration>')
        return lines

    def _process(self, p):
        """The process of one pool: its lanes, nodes, sequence flows and annotations."""
        lines = ['  <bpmn:process id="%s" isExecutable="false">' % p["process"]]
        ids = [i for i in self.order if self.nodes[i]["pool"] == p["id"]]
        if p["lanes"]:
            lines.append('    <bpmn:laneSet id="LaneSet_%s">' % p["id"])
            for lid, lname, _, _ in p["lanes"]:
                lines.append('      <bpmn:lane id="%s" name="%s">' % (lid, _attr(lname)))
                lines += ['        <bpmn:flowNodeRef>%s</bpmn:flowNodeRef>' % i for i in ids
                          if self.nodes[i]["lane"] == lid]
                lines.append('      </bpmn:lane>')
            lines.append('    </bpmn:laneSet>')
        self._flow_elements(p["id"], ids, None, "    ", lines)
        for aid, nid in self.assoc:
            if self.nodes[aid]["pool"] == p["id"]:
                lines.append('    <bpmn:association id="Assoc_%s" sourceRef="%s" targetRef="%s"/>' % (aid, nid, aid))
        lines.append('  </bpmn:process>')
        return lines

    def _flow_elements(self, pool_id, ids, container, indent, lines):
        """Add the nodes and sequence flows that sit directly in container (None: the process itself)."""
        for i in ids:
            n = self.nodes[i]
            if n["parent"] != container:
                continue
            if n["kind"] == "textAnnotation":
                lines.append(indent + '<bpmn:textAnnotation id="%s"><bpmn:text>%s</bpmn:text></bpmn:textAnnotation>'
                             % (i, escape(n["name"])))
                continue
            incoming = "".join('<bpmn:incoming>%s</bpmn:incoming>' % f for f, _, tgt, _, _ in self.seq if tgt == i)
            outgoing = "".join('<bpmn:outgoing>%s</bpmn:outgoing>' % f for f, src, _, _, _ in self.seq if src == i)
            attrs = _name(n["name"])
            if n["kind"] == "boundaryEvent":
                attrs += ' attachedToRef="%s"' % n["attached"]
                if not n["interrupting"]:
                    attrs += ' cancelActivity="false"'
            if n["kind"] == "subProcess" and n["expanded"]:
                lines.append(indent + '<bpmn:subProcess id="%s"%s>%s%s' % (i, attrs, incoming, outgoing))
                self._flow_elements(pool_id, ids, i, indent + "  ", lines)
                lines.append(indent + '</bpmn:subProcess>')
                continue
            event = '<bpmn:%sEventDefinition id="Def_%s"/>' % (n["event"], i) if n["event"] else ""
            lines.append(indent + '<bpmn:%s id="%s"%s>%s%s%s</bpmn:%s>'
                         % (n["kind"], i, attrs, incoming, outgoing, event, n["kind"]))
        for f, src, tgt, name, _ in self.seq:
            if self.nodes[src]["pool"] == pool_id and self.nodes[src]["parent"] == container:
                lines.append(indent + '<bpmn:sequenceFlow id="%s"%s sourceRef="%s" targetRef="%s"/>'
                             % (f, _name(name), src, tgt))

    def _diagram(self):
        """Where every pool, lane, node and flow is drawn."""
        lines = ['  <bpmndi:BPMNDiagram id="Diagram_%s"><bpmndi:BPMNPlane id="Plane_%s" bpmnElement="Collab_%s">'
                 % (self.name, self.name, self.name)]
        for p in self.pools:
            lines.append(_shape(p["id"], p["x"], p["y"], p["w"], p["h"], ' isHorizontal="true"'))
            for lid, _, ly, lh in p["lanes"]:
                lines.append(_shape(lid, p["x"] + 30, ly, p["w"] - 30, lh, ' isHorizontal="true"'))
        for i in self.order:
            n = self.nodes[i]
            attrs = ""
            if n["kind"] == "subProcess":
                attrs = ' isExpanded="%s"' % ("true" if n["expanded"] else "false")
            if n["level"]:
                attrs += ' color:background-color="%s"' % GROUP_COLORS[group_of(n["level"])]
            lines.append(_shape(i, n["x"], n["y"], n["w"], n["h"], attrs, _label(n["label"]) if n["label"] else ""))
        for f, src, tgt, _, wps in self.seq + self.msg:
            points = "".join('<di:waypoint x="%g" y="%g"/>' % xy for xy in (wps or self.auto_wps(src, tgt)))
            if self.labels.get(f):
                points += _label(self.labels[f])
            lines.append('    <bpmndi:BPMNEdge id="%s_di" bpmnElement="%s">%s</bpmndi:BPMNEdge>' % (f, f, points))
        for aid, nid in self.assoc:
            ann, el = self.nodes[aid], self.nodes[nid]
            # From the side of the element that faces the annotation, to the middle of the annotation's left edge.
            ax, ay = ann["x"], ann["cy"]
            ex = min(max(ax, el["x"]), el["x"] + el["w"])
            ey = el["y"] if ay < el["y"] else el["y"] + el["h"] if ay > el["y"] + el["h"] else ay
            if el["x"] <= ax <= el["x"] + el["w"]:
                ex = ax + 4
            lines.append('    <bpmndi:BPMNEdge id="Assoc_%s_di" bpmnElement="Assoc_%s"><di:waypoint x="%g" y="%g"/>'
                         '<di:waypoint x="%g" y="%g"/></bpmndi:BPMNEdge>' % (aid, aid, ex, ey, ax, ay))
        lines.append('  </bpmndi:BPMNPlane></bpmndi:BPMNDiagram>')
        return lines
