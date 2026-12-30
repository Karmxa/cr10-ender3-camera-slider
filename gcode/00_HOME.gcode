; SAFE Y-ONLY HOME + UNLOCK LIMITS
; Use this instead of the LCD's "Auto Home" button!
; Homes the carriage all the way back to the Y click-switch (sets Y=0 at the very end)
; and unlocks software limits so you get 100% of the CR-10 rail!
M201 Y50
M204 P50 T50
M203 Y25
M205 Y1.0
G28 Y
M211 S0
M84
