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
; SOLO TALKING-HEAD DRIFT: ~2.5 minutes across 290mm (2 mm/sec)
; Pairs amazingly with SCORP-Mini 2 AI Tracking!
G28 Y
M211 S0
G1 Y5 F600
G4 S5          ; 5-second countdown so you can get in front of camera
G1 Y295 F120   ; Ultra-subtle ~2.5-minute drift (2 mm/sec)
M84
