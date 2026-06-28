import time
from click import echo
import serial

#Request message format for Yihua 3010DB power supply
# | Bytes   | Meaning       | Example                             |
# | ------- | ------------- | ----------------------------------- |
# | `YHPPS` | TX header     | `YHPPS`                             |
# | `VVVV`  | Voltage ×100  | `0550` = 5.50 V                     |
# | `H/C`   | OCP mode      | `H` = foldback disabled, `C` = trip |
# | `IIIII` | Current ×1000 | `00075` = 0.075 A                   |
# | `O/N`   | Output        | `O` = ON, `N` = OFF                 |



#Response message format for Yihua 3010DB power supply
# | Bytes    | Meaning                |
# | -------- | ---------------------- |
# | `YHPPSU` | RX header              |
# | `VVVV`   | Measured voltage ×100  |
# | `IIIII`  | Measured current ×1000 |
# | `W/B`    | Status                 |


# Status B (Protection Latched)

# Status B is generated when the PSU is operating in C (trip) mode and the current limit is exceeded for approximately 2 seconds.

# Normal (W)
#       │
#       │ Overcurrent
#       ▼
# Current limit
#       │
#       │ ~2 s
#       ▼
# Output OFF
# Status = B


# Characteristics
# Output is switched OFF.
# Protection latch is set.
# The latch is volatile (RAM only).
# Recovery methods
# 1. Software reset (preferred)
# ...N

# followed by

# ...O

# Result:

# Output ON
# Status returns to W
# 2. Communication timeout

# Stop transmitting for more than approximately 2 seconds.

# Observed behavior:

# PC mode
# Status B
# Output OFF

# ↓

# PC timeout

# ↓

# PC indicator disappears

# ↓

# Send ...O

# ↓

# Output ON
# Status still B

# The protection history is not cleared, but the output is allowed to turn on again.

# 3. Front-panel power cycle

# Powering the PSU OFF using the front-panel power switch and then ON again completely clears the protection state.

# Observed behavior:

# Status B
#         │
# Front-panel OFF
#         │
# Front-panel ON
#         ▼
# Status W

# This proves that:

# B is not stored in EEPROM or flash
# it is a volatile firmware flag
# it is initialized to W during boot
# Updated state diagram
#                   Overcurrent (>2 s)

#           +------------------------------+
#           |                              |
#           v                              |
# +------------------+               +------------------+
# | W                |               | B                |
# | Output ON        |-------------->| Output OFF       |
# +------------------+               +------------------+
#         ^                                   |
#         |                                   |
#         | N → O                             |
#         +-----------------------------------+

#                 or

#         Power OFF / ON

# Communication timeout behaves differently:

# B
# │
# │ Stop serial >2 s
# ▼
# Local mode

# │
# │ Send ...O
# ▼
# Output ON
# Status remains B
# Current understanding of the status byte
# Status	Meaning	Output
# W	Normal operation	ON or OFF according to O/N
# B	Protection trip has occurred (volatile latch)	Usually OFF immediately after trip, but can be ON again after a communication timeout and subsequent ...O command





try:
    ser = serial.Serial(
        port="COM13",
        baudrate=9600,
        parity=serial.PARITY_ODD,
        bytesize=serial.EIGHTBITS,
        stopbits=serial.STOPBITS_ONE,
        timeout=0.3
    )
    time.sleep(1.0)
    
    # 1. Clear out and initialize registers
    print("Yihua 3010DB Power Supply Handshake Initialization...")
    # ser.write(b"YHPPSU\r\n")
    time.sleep(0.2)


    
    while True:
        ser.write(b"YHPPS0550C00075O")
        
        ser.flush()
        
        buffer = b""
        for _ in range(100):
            buffer += ser.read(1)

            idx = buffer.find(b"YHPPSU")
            if idx != -1 and len(buffer) >= idx + 16:
                frame = buffer[idx:idx+16]
                print(frame, len(frame), frame.hex())
                buffer = buffer[idx+16:]
        time.sleep(1)
    
    

except Exception as e:
    print(f"Error: {e}")
