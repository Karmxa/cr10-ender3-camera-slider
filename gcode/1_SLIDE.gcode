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
; CINEMATIC ONE-WAY SLIDE: ~58 seconds across 290mm (5 mm/sec)
G28 Y          ; Home to start
M211 S0        ; Unlock full CR-10 travel
G1 Y5 F600     ; Move slightly off switch
G4 S3          ; 3-second countdown before shot starts!
G1 Y295 F300   ; Smooth ~1-minute glide across 290mm (safe CR-10 travel)
M84            ; Turn off motor (silent)
