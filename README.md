# Python RF Course Utilities

A comprehensive utilities package for Python-based RF lab automation and signal processing, designed for educational purposes in RF engineering courses.

## Overview

This package provides three main submodules:

- **`scpi`** - SCPI instrument control with automatic error handling
- **`arb`** - Arbitrary waveform generation and signal processing
- **`qt`** - PyQt6 GUI utilities for lab applications

## Features

### SCPI Instrument Control (`scpi`)

Robust instrument communication with built-in error handling and logging.

**Key Features:**
- Automatic SCPI error queue monitoring
- Connection retry logic with timeout handling
- Type-safe query responses (str, float, int)
- Comprehensive logging of all operations
- Factory method for easy connection setup

**Example:**
```python
import logging
from python_rf_course_utils.scpi import SCPIWrapper

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Connect to spectrum analyzer with retry logic
rm, sa = SCPIWrapper.connect(
    ip='192.168.1.105',
    log=logger,
    name='SA',
    max_retries=3
)

if sa is None:
    print("Connection failed")
    exit(1)

# Write commands with automatic error checking
sa.write("*RST")
sa.write("FREQ:CENT 1GHz")
sa.write("FREQ:SPAN 10MHz")

# Query with type conversion
success, center_freq = sa.query("FREQ:CENT?", expected_type=float)
if success:
    print(f"Center frequency: {center_freq/1e9:.3f} GHz")

# Close connections
sa.instr.close()
rm.close()
```

### Arbitrary Waveform Generation (`arb`)

Signal generation utilities for test and measurement applications.

**Functions:**
- `multitone()` - Multi-tone signal generator with flat amplitude
- `xrandn_bw()` - Narrowband QPSK signal with controlled bandwidth
- `rcosdesign()` - Raised cosine FIR filter design (MATLAB-compatible)

**Example:**
```python
import numpy as np
import matplotlib.pyplot as plt
from python_rf_course_utils.arb import multitone, xrandn_bw

# Generate multi-tone signal
BW = 10e6      # 10 MHz bandwidth
Ntones = 20    # 20 tones
Fs = 100e6     # 100 MHz sampling rate
x, X, F = multitone(BW, Ntones, Fs, Nfft=4096, DEBUG=True)

# Plot frequency spectrum
plt.figure()
plt.plot(F/1e6, 20*np.log10(np.abs(X)))
plt.xlabel('Frequency (MHz)')
plt.ylabel('Magnitude (dB)')
plt.title('Multi-tone Signal Spectrum')
plt.grid(True)
plt.show()

# Generate narrowband QPSK signal
Fs = 20e6      # 20 MHz sampling rate
BW = 3e6       # 3 MHz bandwidth
signal = xrandn_bw(Fs, BW, N=1000)
print(f"Generated {len(signal)} samples")
```

### PyQt6 GUI Utilities (`qt`)

Simplified GUI development tools for lab automation applications.

**Components:**
- `PlotWidget` - MATLAB-like plotting widget with interactive features
- `h_gui` - Unified widget handler for signals and values
- `setup_logger()` - Integrated logging to GUI and console

**Example:**
```python
import sys
import numpy as np
from PyQt6.QtWidgets import QApplication, QMainWindow, QVBoxLayout, QWidget, QPushButton
from python_rf_course_utils.qt import PlotWidget, h_gui

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()

        # Create plot widget
        self.plot = PlotWidget()

        # Create button with handler
        self.btn = QPushButton("Plot Data")
        self.btn_handler = h_gui(self.btn, self.on_plot_click)

        # Layout
        widget = QWidget()
        layout = QVBoxLayout()
        layout.addWidget(self.plot)
        layout.addWidget(self.btn)
        widget.setLayout(layout)
        self.setCentralWidget(widget)

    def on_plot_click(self):
        x = np.linspace(0, 10, 1000)
        y = np.sin(2*np.pi*x)
        self.plot.plot(x, y, line='b-', xlabel='Time (s)',
                      ylabel='Amplitude', title='Sine Wave')

app = QApplication(sys.argv)
window = MainWindow()
window.show()
app.exec()
```

## Installation

### For Development (Editable Install)
```bash
# Clone the repository
cd python_rf_course_utils

# Install in editable mode
pip install -e .
```

### Dependencies

Core dependencies (automatically installed):
- `numpy>=2.3.4` - Numerical computing
- `scipy>=1.16.3` - Scientific computing and signal processing
- `matplotlib>=3.10.7` - Plotting and visualization
- `PyVISA>=1.15.0` - VISA instrument communication
- `PyVISA-py>=0.8.1` - Pure Python VISA backend
- `PyQt6>=6.10.0` - GUI framework
- `pyqtgraph>=0.13.7` - Fast plotting library

## Package Structure

```
python_rf_course_utils/
├── scpi/
│   ├── __init__.py
│   └── SCPI_wrapper.py       # SCPIWrapper class
├── arb/
│   ├── __init__.py
│   ├── multitone.py          # Multi-tone generator
│   └── nbw.py                # Narrowband signal utilities
└── qt/
    ├── __init__.py
    ├── logging_widget.py     # GUI logging handler
    ├── pyqt2python.py        # Widget handler (h_gui)
    └── plot_widget.py        # MATLAB-like plotting
```

## Usage Patterns

### SCPI Instrument Control Pattern

```python
# 1. Setup logging
import logging
logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.DEBUG)

# 2. Connect with retry logic
from python_rf_course_utils.scpi import SCPIWrapper
rm, instr = SCPIWrapper.connect(ip='192.168.1.10', log=logger, name='INSTR')

# 3. Use wrapper for commands (with error checking)
instr.write("*RST")

# 4. Use raw instrument for application-specific operations
raw_instr = instr.instr
response = raw_instr.query("MEAS:VOLT?")

# 5. Always close
instr.instr.close()
rm.close()
```

### Signal Generation Pattern

```python
from python_rf_course_utils.arb import multitone, xrandn_bw
import numpy as np

# Multi-tone for testing frequency response
x_multitone = multitone(BW=10e6, Ntones=10, Fs=100e6)

# Narrowband for realistic modulated signals
x_qpsk = xrandn_bw(Fs=20e6, BW=1e6, N=1000)

# Both signals are normalized and periodic
assert np.max(np.abs(x_multitone)) <= 1.0
assert np.max(np.abs(x_qpsk)) <= 1.0
```

## Contributing

This package is designed for educational use in RF courses. Contributions should focus on:
- Clear, well-documented code suitable for teaching
- Robust error handling for lab environment reliability
- MATLAB-like interfaces where appropriate for student familiarity

## License

Educational use - check with course instructor for distribution rights.

## Support

For issues, questions, or contributions, please contact the course instructor or check the course repository.
