; ============================================================================
; CR-10 V1 + Ender 3 Pro Motorized Camera Slider Preset
; Tuned for FeiyuTech SCORP-Mini 2 + Sony ZV-E10 (Ultra-Smooth Soft-Start)
; TIP: Turn the LCD knob while running to change speed live (FR 100%)!
; ============================================================================
M201 Y50       ; Soft maximum acceleration (50 mm/s^2 - no gimbal wobble!)
M204 P50 T50   ; Apply 50 mm/s^2 acceleration to all moves
M203 Y25       ; Safety speed cap (25 mm/s max)
M205 Y1.0      ; Ultra-low jerk (1 mm/s) for buttery starts & stops
G90            ; Use absolute millimeters
; SAFE FIRST TEST: Homes to switch, slides 100mm slowly, then stops.
; Keep one hand near the power switch on your very first run!
G28 Y          ; Home Y-axis to the limit switch (0mm)
M211 S0        ; Allow travel past Ender 3's 235mm default limit
G4 S1          ; Pause 1 second
G1 Y100 F300   ; Gently slide 100mm (~4 inches) at 5 mm/sec (20 seconds)
G4 S2          ; Pause 2 seconds
G1 Y5 F300     ; Gently return near start
M84            ; Relax motor (silent)
