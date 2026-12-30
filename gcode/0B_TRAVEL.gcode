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
; TRAVEL CHECK (run with NO camera on it!). Steps out in 50mm increments, pausing 4s each.
; Watch the carriage. Press the LCD knob > Stop Print, or flip the power switch,
; the moment it nears the end of the rail, and note the last SAFE number.
G28 Y
M211 S0
G1 Y50 F300
G4 S4
G1 Y100 F300
G4 S4
G1 Y150 F300
G4 S4
G1 Y200 F300
G4 S4
G1 Y250 F300
G4 S4
G1 Y295 F300
G4 S4
G1 Y5 F600
M84
