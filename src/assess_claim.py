"""Inside the subprocess "Assess claim".

AI services classify the damage, estimate the amount and score the fraud risk. The system notifies
a claims handler when its estimate is uncertain (L2a) and hands suspicious cases to a fraud
investigator (L4). A business rule then sets the case class (L1).

Coordinates are in pixels; shapes are placed by their centre.
"""
from bpmnlib import Model

WIDTH = 1250  # both pools are this wide


def build():
    m = Model("AssessClaim")
    m.pool("System", "EuroSecure claims system (rules engine and AI services)", 0, 0, WIDTH, 370)
    m.pool("Staff", "EuroSecure claims staff (claims handler, fraud investigator)", 0, 410, WIDTH, 60,
           collapsed=True)

    S, P = "System", "SP_assess"
    m.node(P, "subProcess", "Assess claim", 640, 185, S, w=1150, h=320, expanded=True)
    m.node("a_start", "startEvent", None, 105, 135, S, parent=P)
    m.node("a_cls", "serviceTask", "Classify damage category (AI)\n[L2a]", 215, 135, S, parent=P, level="L2a",
           w=130)
    m.node("a_est", "serviceTask", "Estimate amount and complexity (AI)\n[L2a]", 375, 135, S, parent=P,
           level="L2a", w=130)
    m.node("a_esc", "boundaryEvent", "low confidence", 405, 180, S, parent=P, attached="a_est",
           interrupting=False, event="escalation", label=(412, 196, 90, 14))
    m.node("a_notify", "sendTask", "Notify claims handler\n[L2a]", 505, 270, S, parent=P, level="L2a")
    m.node("a_endn", "endEvent", "Handler informed", 625, 270, S, parent=P)
    m.node("a_fraud", "serviceTask", "Score fraud and anomaly risk (AI)\n[L4]", 535, 135, S, parent=P, level="L4",
           w=130)
    m.node("a_g1", "exclusiveGateway", "Fraud risk high?", 670, 135, S, parent=P, label=(628, 96, 90, 14))
    m.node("a_deleg", "sendTask", "Delegate case to fraud investigator\n[L4]", 790, 270, S, parent=P, level="L4")
    m.node("a_recv", "receiveTask", "Receive investigation result\n[L4]", 940, 270, S, parent=P, level="L4")
    m.node("a_g2", "exclusiveGateway", None, 940, 135, S, parent=P)
    m.node("a_class", "businessRuleTask", "Determine case class\n[L1]", 1060, 135, S, parent=P, level="L1")
    m.node("a_end", "endEvent", "Claim assessed", 1175, 135, S, parent=P)
    m.annotate("a_class", "Rules use amount, clear facts, claims history, critical facts and the fraud result",
               1012, 222, w=196, h=62)

    m.flow("a_start", "a_cls")
    m.flow("a_cls", "a_est")
    m.flow("a_est", "a_fraud")
    m.flow("a_fraud", "a_g1")
    m.flow("a_g1", "a_g2", "no", label=(780, 117, 20, 14))
    m.flow("a_g1", "a_deleg", "yes", wps=[(670, 160), (670, 270), (730, 270)], label=(676, 232, 24, 14))
    m.flow("a_deleg", "a_recv")
    m.flow("a_recv", "a_g2", wps=[(940, 225), (940, 160)])
    m.flow("a_g2", "a_class")
    m.flow("a_class", "a_end")
    m.flow("a_esc", "a_notify", wps=[(405, 198), (405, 270), (445, 270)])  # the estimate goes on meanwhile
    m.flow("a_notify", "a_endn")

    m.message("a_notify", "Staff", "notification", wps=[(505, 315), (505, 410)], label=(512, 372, 70, 14))
    m.message("a_deleg", "Staff", "suspicious case", wps=[(780, 315), (780, 410)], label=(684, 372, 90, 14))
    m.message("Staff", "a_recv", "investigation result", wps=[(940, 410), (940, 315)], label=(947, 372, 120, 14))
    return m
