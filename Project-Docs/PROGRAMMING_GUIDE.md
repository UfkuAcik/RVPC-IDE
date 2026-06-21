# RVPC Programming Guide (WCH-LinkE & IDE)

This guide explains how to connect, write code for, compile, and flash the RVPC (Olimex Retro-Computer) board from scratch using my custom built-in IDE.

---

## 1. Hardware Preparation & Connections

You will need two main devices: the **RVPC Board** and the **WCH-LinkE Programmer**.

### Hardware Connection

Connect the devices using two separate USB ports on your PC:

1. **RVPC Power:** Connect the RVPC board to a USB port on your PC using a **USB to 5V Barrel Adapter**.
2. **Programmer:** Connect the WCH-LinkE programmer to another USB port on your PC.
3. **Data Lines:** Connect **only** the `GND` and `SWIO` wires between the programmer and the RVPC.

**Connection Diagram:**
```text
[PC USB Port 1] ---> (USB to 5V Barrel Adapter) ---> [ RVPC Board ]
                                                       |      |
                                                     (GND)  (SWIO/PGM)
                                                       |      |
[PC USB Port 2] ---> (USB Cable) ------------------> [ WCH-LinkE ]
```

*Note: Make sure your PS/2 keyboard is **unplugged** while programming. The SWIO (PD1) pin is shared with the keyboard interface.*

---

## 2. Software Usage (The RVPC IDE)

I manage everything through a modern, standalone Python IDE that I created. It requires zero external installations.

To start the IDE, open your terminal/command prompt in the project folder and run:
```bash
python rvpc_gui.py
```

### IDE Features
- **File Explorer (Left Panel):** Browse your project folders and files (like `src/main.c`). Double-click any file to open it.
- **Colored Editor (Middle Panel):** Write your C code here. I added automatic syntax highlighting (similar to VSCode) and an auto-save function (Ctrl+S).
- **Terminal & Controls (Right Panel):** View real-time logs of the compilation and flashing process.

### Step-by-Step Workflow
1. **Select Project:** Click the `Select Folder` button at the top to choose a PlatformIO project (e.g., `buzzer_test`).
2. **Setup:** Click `⚙️ Setup` (only required once) to install PlatformIO in the background.
3. **Check Connection:** Click the `🔗 Check Connection` button at the top right.
   - If you see **🟢 WCH-LinkE Connected**, you are good to go!
   - If you see **🔴 Device Not Found**, check your USB cable and SWIO/GND jumper wires.
4. **Code & Save:** Double-click `main.c` from the file explorer, make your changes, and hit `Ctrl+S` (or click Save).
5. **Flash:** Click the green **🚀 Flash** button. The IDE will automatically re-verify the hardware connection, compile your code, and upload it to the CH32V003 chip in seconds.

---

## 3. Writing New Code

You should write all your code inside the `src/main.c` file of your selected project folder.

### Basic C Functions (WCH SDK)
Here are some simple commands to get you started:
- `Delay_Ms(100);` : Pauses the program for 100 milliseconds.
- `GPIO_WriteBit(GPIOC, GPIO_Pin_4, 1);` : Sends power to pin PC4 (Turns buzzer/LED ON).
- `GPIO_WriteBit(GPIOC, GPIO_Pin_4, 0);` : Cuts power from pin PC4 (Turns buzzer/LED OFF).

Have fun hacking!
