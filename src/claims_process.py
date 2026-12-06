"""The end-to-end claims process, from the first report to the closed claim.

Three pools: the claimant (a black box), the claims system (rules engine and AI services) and the
claims staff, with one lane per role. Every activity shows its level of automation in brackets,
such as [L4], and has the fill colour of that level's group.

Coordinates are in pixels; shapes are placed by their centre.
"""
from bpmnlib import Model

WIDTH = 1520  # all three pools are this wide


def build():
    m = Model("ClaimsProcess")

    # Pools and lanes
    m.pool("Claimant", "Claimant", 0, 0, WIDTH, 60, collapsed=True)
    m.pool("System", "EuroSecure claims system (rules engine and AI services)", 0, 95, WIDTH, 410)
    lanes = [("Lane_SC", "Service center agent", 545, 110), ("Lane_CH", "Claims handler", 655, 120),
             ("Lane_SR", "Senior claims handler", 775, 110), ("Lane_CO", "Compliance officer", 885, 110),
             ("Lane_FI", "Fraud investigator", 995, 120), ("Lane_QM", "Claims quality manager", 1115, 110)]
    m.pool("Staff", "EuroSecure claims staff", 0, 545, WIDTH, 680, lanes=lanes)

    # The claims system: capture, assess, then one path per case class
    S = "System"
    m.node("M_start", "startEvent", "Claim\nreported", 100, 170, S, event="message", label=(38, 124, 44, 28))
    m.node("M_capture", "subProcess", "Capture and structure claim\n[L4]", 220, 170, S, level="L4")
    m.node("M_assess", "subProcess", "Assess claim\n[L2a, L4]", 380, 170, S, level="L4")
    m.node("M_gw", "exclusiveGateway", "Case class?", 500, 170, S, label=(455, 128, 60, 14))
    m.node("M_simple", "subProcess", "Settle simple claim automatically\n[L2c]", 640, 170, S, level="L2c")
    m.node("M_medium", "subProcess", "Prepare recommendation\n[L7a]", 640, 280, S, level="L7a")
    m.node("M_complex", "subProcess", "Co-develop settlement\n[L8]", 790, 390, S, level="L8")
    m.node("M_large", "subProcess", "Prepare decision for approval\n[L6]", 960, 390, S, level="L6")
    m.node("M_merge", "exclusiveGateway", None, 1120, 170, S)
    m.node("M_exec", "subProcess", "Pay or reject, inform and close\n[L9b]", 1250, 170, S, level="L9b")
    m.node("M_end", "endEvent", "Claim closed", 1380, 170, S, event="message")

    m.flow("M_start", "M_capture")
    m.flow("M_capture", "M_assess")
    m.flow("M_assess", "M_gw")
    m.flow("M_gw", "M_simple", "simple", label=(530, 150, 40, 14))
    m.flow("M_gw", "M_medium", "medium", wps=[(500, 195), (500, 280), (575, 280)], label=(510, 261, 50, 14))
    m.flow("M_gw", "M_complex", "complex or sensitive", wps=[(500, 195), (500, 390), (725, 390)],
           label=(510, 371, 120, 14))
    m.flow("M_gw", "M_large", "above €10,000", wps=[(500, 195), (500, 475), (940, 475), (940, 440)],
           label=(510, 456, 90, 14))
    m.flow("M_gw", "M_merge", "fraud confirmed", wps=[(500, 145), (500, 107), (1120, 107), (1120, 145)],
           label=(760, 90, 100, 14))
    m.flow("M_complex", "M_large")  # complex cases also need the approvals of large ones
    m.flow("M_simple", "M_merge")
    m.flow("M_medium", "M_merge", wps=[(705, 280), (1120, 280), (1120, 195)])
    m.flow("M_large", "M_merge", wps=[(1025, 390), (1120, 390), (1120, 195)])
    m.flow("M_merge", "M_exec")
    m.flow("M_exec", "M_end")

    # The claims staff: delegated cases, decisions, approvals, monitoring and explanations
    H = "Staff"
    m.node("H_phone", "userTask", "Record phone claim\n[L11]", 125, 600, H, "Lane_SC", level="L11")
    m.node("H_deleg", "userTask", "Complete delegated case\n[L4]", 220, 715, H, "Lane_CH", level="L4")
    m.node("H_review", "userTask", "Accept or refuse recommendation\n[L7a]", 640, 715, H, "Lane_CH", level="L7a")
    m.node("H_codev", "userTask", "Co-develop settlement\n[L8]", 790, 715, H, "Lane_CH", level="L8")
    m.node("H_first", "userTask", "Give first approval\n[L6]", 960, 715, H, "Lane_CH", level="L6")
    m.node("H_second", "userTask", "Give second approval\n[L6]", 960, 830, H, "Lane_SR", level="L6")
    m.node("H_g50", "exclusiveGateway", "≥ €50,000?", 1090, 830, H, "Lane_SR", label=(1060, 790, 60, 14))
    m.node("H_comp", "userTask", "Approve as compliance unit\n[L6]", 1090, 940, H, "Lane_CO", level="L6")
    m.node("H_join", "exclusiveGateway", None, 1200, 830, H, "Lane_SR")
    m.node("H_end", "endEvent", "Approvals given", 1280, 830, H, "Lane_SR", event="message")
    m.node("H_fraud", "subProcess", "Investigate suspected fraud\n[L4]", 380, 1055, H, "Lane_FI", level="L4")
    m.node("H_monitor", "userTask", "Monitor automatic settlements\n[L3]", 540, 1170, H, "Lane_QM", level="L3")
    m.node("H_explain", "userTask", "Explain the case to the claimant\n[L12]", 1430, 715, H, "Lane_CH",
           level="L12")

    m.flow("H_first", "H_second")  # four-eyes principle above €10,000
    m.flow("H_second", "H_g50")
    m.flow("H_g50", "H_comp", "yes", label=(1096, 863, 24, 14))
    m.flow("H_g50", "H_join", "no", label=(1130, 813, 20, 14))
    m.flow("H_comp", "H_join", wps=[(1150, 940), (1200, 940), (1200, 855)])
    m.flow("H_join", "H_end")

    # Messages between the claimant, the system and the staff
    m.message("Claimant", "M_start", "online", wps=[(100, 60), (100, 152)], label=(58, 68, 36, 14))
    m.message("Claimant", "H_phone", "phone call", wps=[(140, 60), (140, 555)], label=(146, 68, 62, 14))
    m.message("H_phone", "M_start", "recorded\nclaim", wps=[(100, 555), (100, 188)], label=(40, 400, 50, 28))
    m.message("M_capture", "H_deleg", "critical case / completed", wps=[(210, 220), (210, 670)],
              label=(237, 513, 150, 14))
    m.message("H_deleg", "M_capture", None, wps=[(230, 670), (230, 220)])
    m.message("M_assess", "H_fraud", "suspicious case / result", wps=[(370, 220), (370, 1005)],
              label=(397, 952, 140, 14))
    m.message("H_fraud", "M_assess", None, wps=[(390, 1005), (390, 220)])
    m.message("M_medium", "H_review", "candidate / decision", wps=[(630, 330), (630, 670)],
              label=(657, 513, 120, 14))
    m.message("H_review", "M_medium", None, wps=[(650, 670), (650, 330)])
    m.message("M_complex", "H_codev", "synchronize", wps=[(780, 440), (780, 670)], label=(807, 513, 70, 14))
    m.message("H_codev", "M_complex", None, wps=[(800, 670), (800, 440)])
    m.message("M_large", "H_first", "decision to approve", wps=[(960, 440), (960, 670)], label=(967, 610, 110, 14))
    m.message("H_end", "M_large", "approvals", wps=[(1280, 812), (1280, 458), (980, 458), (980, 440)],
              label=(1286, 610, 60, 14))
    m.message("System", "H_monitor", "every settlement / intervention", wps=[(525, 505), (525, 1125)],
              label=(562, 1072, 180, 14))
    m.message("H_monitor", "System", None, wps=[(555, 1125), (555, 505)])
    m.message("M_end", "Claimant", "decision, payment", wps=[(1380, 152), (1380, 60)], label=(1282, 68, 94, 14))
    m.message("Claimant", "H_explain", "explanation asked / given", wps=[(1415, 60), (1415, 670)],
              label=(1452, 505, 64, 42))
    m.message("H_explain", "Claimant", None, wps=[(1445, 670), (1445, 60)])
    return m
