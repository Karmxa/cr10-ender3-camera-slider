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
; HANDS-FREE PING-PONG LOOP (~10 minutes total, slow 3 mm/sec back & forth)
; Set SCORP-Mini 2 AI Tracking ON, start this file, and film freely!
G28 Y
M211 S0
G1 Y5 F600
G4 S5          ; 5-second countdown to get into position
; --- Pass 1 ---
G1 Y295 F180
G4 S3
G1 Y5 F180
G4 S3
; --- Pass 2 ---
G1 Y295 F180
G4 S3
G1 Y5 F180
G4 S3
; --- Pass 3 ---
G1 Y295 F180
G4 S3
G1 Y5 F180
G4 S3
M84
