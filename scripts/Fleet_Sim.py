def handleTimerEvent():

    # Fleet simulator v2: Gateway Timer Script, Fixed Delay, 1000 ms
    # Paste this UNDER the line "def handleTimerEvent():" (keep the 4 spaces).
    # New in v2:
    #   1) The site list is built by itself: every UDT instance inside the
    #      Fleet folder is a site. Add 1 site or 1000, no edit needed.
    #   2) A brand-new site has empty (null) values. They get a starting value
    #      so the site comes alive by itself.
    # Each site: 1) PHYSICS   2) PLC RULES   3) SIS RULES

    FOLDER = "[default]Fleet"
    FLEET = FOLDER + "/"

    # Build the site list from what really exists in the folder
    SITES = []
    for r in system.tag.browse(FOLDER).getResults():
        if str(r["tagType"]) == "UdtInstance":
            SITES.append(str(r["name"]))

    # Starting values, used ONLY when a tag is empty (null) on a new site
    DEFAULTS = {
        "LT-101": 50.0, "LT-101_mA": 12.0, "PT-101": 0.0,
        "P-101_CMD": False, "P-101_RUN": False,
        "LSHH-101": False, "HS-101": False, "XV-101": True,
        "PLC/Start_SP": 80.0, "PLC/Stop_SP": 15.0, "PLC/Tripped": False,
        "PLC/Trip_Reason": "", "PLC/Reset": False, "PLC/Run_Seconds": 0.0,
        "PLC/Level_Stuck": False, "PLC/Stuck_Ref": 50.0,
        "PLC/Stuck_Minutes": 0.0,
        "SIS/Pump_Stop": False, "SIS/Reset": False,
        "Sim/Real_Level": 50.0, "Sim/Speed": 300.0, "Sim/Overflow": False,
        "Sim/LT_Frozen": False, "Sim/LT_Wire_Cut": False,
        "Sim/Block_Pipe": False, "Sim/Leak": False, "Sim/Motor_Dead": False,
    }

    def run_site(BASE):

        SCAN = 1.0   # seconds between two runs of this script

        names = [
            "LT-101", "LT-101_mA", "PT-101", "P-101_CMD", "P-101_RUN",
            "LSHH-101", "HS-101", "XV-101",
            "PLC/Start_SP", "PLC/Stop_SP", "PLC/Tripped", "PLC/Trip_Reason",
            "PLC/Reset", "PLC/Run_Seconds", "PLC/Level_Stuck", "PLC/Stuck_Ref",
            "PLC/Stuck_Minutes",
            "SIS/Pump_Stop", "SIS/Reset",
            "Sim/Real_Level", "Sim/Speed", "Sim/Overflow", "Sim/LT_Frozen",
            "Sim/LT_Wire_Cut", "Sim/Block_Pipe", "Sim/Leak", "Sim/Motor_Dead",
        ]

        # Read every tag once, into a dictionary called t
        values = system.tag.readBlocking([BASE + n for n in names])
        t = {}
        out = {}   # everything we want to write at the end goes in here
        for i in range(len(names)):
            v = values[i].value
            if v is None:
                v = DEFAULTS[names[i]]      # new site: give a starting value
                out[names[i]] = v           # and store it in the tag
            t[names[i]] = v

        # =====================================================================
        # BLOCK 1: PHYSICS (the real world: oil, tank, pump, sensors)
        # =====================================================================
        site_hours = SCAN * t["Sim/Speed"] / 3600.0   # site time that passed this scan

        level = t["Sim/Real_Level"]                    # 1% of level = 1 m3
        overflow = t["Sim/Overflow"]

        # Wells fill the tank: 4 m3/h, only when the well valve is open
        if t["XV-101"]:
            level = level + 4.0 * site_hours

        # The pump really runs only if: commanded, motor is OK, SIS allows it
        running = t["P-101_CMD"] and not t["Sim/Motor_Dead"] and not t["SIS/Pump_Stop"]

        # Pump empties the tank: 8 m3/h
        flow = 0.0
        if running and level > 0.0:
            flow = 8.0
            level = level - flow * site_hours

        if level > 100.0:
            level = 100.0
            overflow = True          # oil on the ground
        if level < 0.0:
            level = 0.0

        # Pressure after the pump
        pressure = 0.0
        if running and level > 0.0:
            pressure = 550.0         # normal
            if t["Sim/Leak"]:
                pressure = 200.0
            if t["Sim/Block_Pipe"]:
                pressure = 1100.0

        # Level sensor LT-101: level -> 4 to 20 mA
        lt_mA = t["LT-101_mA"]
        if not t["Sim/LT_Frozen"]:
            lt_mA = 4.0 + 16.0 * level / 100.0
        if t["Sim/LT_Wire_Cut"]:
            lt_mA = 0.0

        # The SIS float switch is a different sensor: it sees the REAL level
        lshh = level >= 95.0

        out["Sim/Real_Level"] = level
        out["Sim/Overflow"] = overflow
        out["LT-101_mA"] = lt_mA
        out["PT-101"] = pressure
        out["FT-101"] = flow
        out["P-101_RUN"] = running
        out["LSHH-101"] = lshh
        out["ZSC-101"] = not t["XV-101"]

        # =====================================================================
        # BLOCK 2: PLC RULES (the control narrative)
        # =====================================================================
        # Scaling: mA in, % out. After this line the PLC only thinks in %.
        lt = (lt_mA - 4.0) / 16.0 * 100.0
        lt_ok = lt_mA >= 3.8

        cmd = t["P-101_CMD"]
        tripped = t["PLC/Tripped"]
        reason = t["PLC/Trip_Reason"]
        run_seconds = t["PLC/Run_Seconds"]

        # Operator reset from SCADA
        if t["PLC/Reset"]:
            tripped = False
            reason = ""
            out["PLC/Reset"] = False

        if cmd:
            run_seconds = run_seconds + SCAN
            trip = ""
            if not lt_ok:
                trip = "Level bad signal"                    # stop 5
            elif pressure >= 1000.0:
                trip = "Pressure high"                       # stop 2
            elif run_seconds >= 10.0 and pressure < 500.0:
                trip = "Pressure low"                        # stop 3
            elif run_seconds >= 5.0 and not running:
                trip = "Pump failed to start"                # stop 4

            if trip != "":
                cmd = False
                tripped = True
                reason = trip
            elif lt <= t["PLC/Stop_SP"]:
                cmd = False                                  # stop 1 (normal stop)
        else:
            run_seconds = 0.0
            # Start rule: all conditions true
            if (not tripped and lt_ok and lt >= t["PLC/Start_SP"]
                    and pressure < 1000.0 and not running):
                cmd = True

        # Stuck value alarm: wells open + pump off, so the level MUST rise
        stuck = t["PLC/Level_Stuck"]
        stuck_ref = t["PLC/Stuck_Ref"]
        stuck_minutes = t["PLC/Stuck_Minutes"]

        if abs(lt - stuck_ref) >= 2.0:
            stuck_ref = lt           # the level moved: sensor is alive
            stuck_minutes = 0.0
            stuck = False
        elif t["XV-101"] and not cmd and lt_ok:
            stuck_minutes = stuck_minutes + site_hours * 60.0
            if stuck_minutes >= 60.0:
                stuck = True
        else:
            stuck_minutes = 0.0

        out["LT-101"] = lt
        out["P-101_CMD"] = cmd
        out["PLC/Tripped"] = tripped
        out["PLC/Trip_Reason"] = reason
        out["PLC/Run_Seconds"] = run_seconds
        out["PLC/Level_Stuck"] = stuck
        out["PLC/Stuck_Ref"] = stuck_ref
        out["PLC/Stuck_Minutes"] = stuck_minutes

        # =====================================================================
        # BLOCK 3: SIS RULES (the cause and effect chart)
        # It reads only LSHH-101 and HS-101. It only closes and stops.
        # =====================================================================
        xv_open = t["XV-101"]
        pump_stop = t["SIS/Pump_Stop"]

        if lshh:
            xv_open = False          # close the wells
        if t["HS-101"]:
            xv_open = False          # close the wells
            pump_stop = True         # and stop the pump

        # Reset at the site: only works when the cause is gone
        if t["SIS/Reset"]:
            if not lshh and not t["HS-101"]:
                xv_open = True
                pump_stop = False
            out["SIS/Reset"] = False

        out["XV-101"] = xv_open
        out["SIS/Pump_Stop"] = pump_stop

        # Write everything in one go
        paths = []
        vals = []
        for name in out:
            paths.append(BASE + name)
            vals.append(out[name])
        system.tag.writeBlocking(paths, vals)

    # Run every site. If one site has a problem, log it and keep the others running.
    logger = system.util.getLogger("Fleet")
    for site in SITES:
        try:
            run_site(FLEET + site + "/Tank_Battery/")
        except Exception, e:
            logger.error("Site %s failed: %s" % (site, e))