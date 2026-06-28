# YIHUA_3010DB_PSU_CONTROL
YIHUA 3010DB power supply unit UART commands

# YIHUA 3010DB Serial Communication Protocol

> **Disclaimer**
>
> This document is the result of reverse engineering performed on a YIHUA 3010DB laboratory power supply. No official protocol documentation was available from the manufacturer at the time of writing.
>
> All information has been experimentally verified on a physical YIHUA 3010DB unit. Behaviour may differ on other YIHUA models or firmware revisions.

---

# Serial Configuration

| Parameter    | Value   |
| ------------ | ------- |
| Baud Rate    | 9600    |
| Data Bits    | 8       |
| Parity       | **Odd** |
| Stop Bits    | 1       |
| Flow Control | None    |

The PSU continuously transmits measurement frames while connected.

---

# Command Packet (PC → PSU)

The command packet is exactly **16 ASCII bytes** long.

```
YHPPSVVVVMIIIIIX
```

| Field   | Length | Description                     |
| ------- | -----: | ------------------------------- |
| `YHPPS` |      5 | Command header                  |
| `VVVV`  |      4 | Voltage setpoint ×100           |
| `M`     |      1 | Current limit mode (`H` or `C`) |
| `IIIII` |      5 | Current setpoint ×1000          |
| `X`     |      1 | Output state (`O` or `N`)       |

Example:

```
YHPPS0550H00075O
```

Meaning:

```
Voltage : 5.50 V
Current : 0.075 A
Mode    : H (Current limiting)
Output  : ON
```

---

# Voltage Encoding

Voltage is encoded as:

```
Voltage × 100
```

Examples

| Voltage | Encoded |
| ------: | :------ |
|  5.50 V | `0550`  |
| 12.00 V | `1200`  |
| 30.00 V | `3000`  |

---

# Current Encoding

Current is encoded as:

```
Current × 1000
```

Examples

|  Current | Encoded |
| -------: | :------ |
|  0.075 A | `00075` |
|  0.500 A | `00500` |
|  1.000 A | `01000` |
| 10.000 A | `10000` |

---

# Current Limit Mode

One character selects the over-current behaviour.

## H — Constant Current Mode

```
YHPPS0550H00075O
```

Behaviour:

* Constant-current limiting.
* PSU enters CC mode when current limit is reached.
* Output remains enabled.
* When overload is removed the PSU automatically returns to CV mode.

This is the normal laboratory power supply behaviour.

---

## C — Protection (Trip) Mode

```
YHPPS0550C00075O
```

Behaviour:

* Over-current protection (OCP).
* When current exceeds the programmed limit the PSU enters current limiting.
* If the overload remains for approximately **2 seconds**, the PSU disables the output.
* Protection status changes to **B**.

---

# Output Control

| Character | Function   |
| --------- | ---------- |
| `O`       | Output ON  |
| `N`       | Output OFF |

Examples

```
YHPPS0550H00075O
```

Output ON

```
YHPPS0550H00075N
```

Output OFF

---

# Measurement Packet (PSU → PC)

The PSU continuously transmits 16-byte ASCII measurement frames.

```
YHPPSUVVVVIIIIIS
```

| Field    | Length | Description            |
| -------- | -----: | ---------------------- |
| `YHPPSU` |      6 | Response header        |
| `VVVV`   |      4 | Measured voltage ×100  |
| `IIIII`  |      5 | Measured current ×1000 |
| `S`      |      1 | Status                 |

Example

```
YHPPSU055000020W
```

decodes as

```
Voltage : 5.50 V
Current : 0.020 A
Status  : W
```

---

# Status Values

Currently two status values have been identified.

## W

Normal operating state.

Examples:

* Normal CV operation
* Normal CC operation using `H`
* Output enabled
* No protection latched

---

## B

Protection latch active.

Generated after:

* Using **C** mode
* Current limit exceeded
* Approximately 2 second timeout

---

# Protection Behaviour

Using **H**

```
Short circuit
↓

Current limiting

↓

Output remains ON

↓

Short removed

↓

Returns to CV mode
```

Using **C**

```
Short circuit

↓

Current limiting

↓

≈2 seconds

↓

Output OFF

↓

Status = B
```

---

# Recovery From Protection

Three recovery methods have been observed.

## Method 1 — Software Reset (Recommended)

Send

```
...N
```

followed by

```
...O
```

Result

* Output ON
* Status returns to W

---

## Method 2 — Communication Timeout

If serial communication stops for approximately two seconds

```
PC mode

↓

Timeout

↓

PC indicator disappears
```

Sending a new

```
...O
```

command afterwards

* enables the output
* returns to PC mode
* **does not clear status B**

The protection history remains latched.

---

## Method 3 — Front Panel Power Cycle

Turning the PSU OFF then ON using the front panel clears the protection latch.

Result

```
Status B

↓

Power OFF

↓

Power ON

↓

Status W
```

This indicates that the protection latch is stored only in volatile memory.

---

# Keep-Alive Requirement

The PSU does not remain permanently in PC mode.

A valid command must be transmitted periodically.

Observed behaviour:

* Stable operation with command interval ≤ approximately **1.8 seconds**
* After roughly two seconds without receiving a valid command:

  * PC indicator disappears
  * PSU returns to local operation

A keep-alive interval of **1 second** is recommended.

Example:

```python
while True:
    ser.write(command)
    ser.flush()
    time.sleep(1.0)
```

---

# Observed State Machine

```
                 Current > Limit
                       │
                       ▼
               +---------------+
               | Current Limit |
               +---------------+
                       │
             H         │        C
             │         │
             │         ▼
             │   ≈2 seconds
             │         │
             │         ▼
             │   Output OFF
             │   Status = B
             │
             ▼
Return to CV

Recovery:

B
├── N → O        → Status W
├── Power cycle  → Status W
└── Comm timeout → Output restored after O command, Status remains B
```

---

# Known Protocol Summary

| Item            | Value                     |
| --------------- | ------------------------- |
| Header          | `YHPPS`                   |
| Response Header | `YHPPSU`                  |
| Packet Length   | 16 bytes                  |
| Voltage         | ×100                      |
| Current         | ×1000                     |
| Parity          | Odd                       |
| Baud            | 9600                      |
| Stop Bits       | 1                         |
| Keep Alive      | ≈1 second recommended     |
| H               | Constant Current limiting |
| C               | Over-current protection   |
| O               | Output ON                 |
| N               | Output OFF                |
| W               | Normal status             |
| B               | Protection latched        |

---

# Acknowledgements

This protocol documentation was developed through experimental reverse engineering using a YIHUA 3010DB laboratory power supply. It is intended to help others integrate the PSU into automated test systems and open-source control software where no official documentation is available.
