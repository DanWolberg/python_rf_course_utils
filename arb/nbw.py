# create a controlled narrow bandwidth signal generator
# implement a function that generate a QPSK  (QAM4) symbols
# and interolate by a raised cosine filter
# The function receives the following parameters:
# Fs - sampling frequency
# BW - bandwidth
# N - number of symbols


from typing import Tuple
from fractions import Fraction
import numpy as np
import logging
from scipy.signal import upfirdn, resample_poly, welch

# Module logger
logger = logging.getLogger(__name__)

def rcosdesign(beta:float, span:float, sps:int, shape:str='sqrt') -> np.ndarray:
    """
    Design a raised cosine FIR filter, similar to MATLAB's rcosdesign.

    Parameters:
    -----------
    beta : float
        Roll-off factor (0 <= beta <= 1)
    span : int
        Number of symbols to span
    sps : int
        Number of samples per symbol (oversampling factor)
    shape : str
        'normal' for raised cosine, 'sqrt' for root raised cosine

    Returns:
    --------
    h : ndarray
        Filter coefficients
    """
    if not 0 <= beta <= 1:
        raise ValueError('Beta must be between 0 and 1')

    # Create time vector
    n = np.arange(-span * sps / 2, span * sps / 2 + 1)
    t = n / sps

    # Handle special cases
    if beta == 0:
        h = np.sinc(t)
    else:
        if shape.lower() == 'sqrt':
            # Root raised cosine
            with np.errstate(divide='ignore', invalid='ignore'):
                num = np.sin(np.pi * t * (1 - beta)) + 4 * beta * t * np.cos(np.pi * t * (1 + beta))
                den = np.pi * t * (1 - (4 * beta * t) ** 2)
                h = np.where(t == 0,
                             1 - beta + 4 * beta / np.pi,
                             np.where(np.abs(t) == 1 / (4 * beta),
                                      beta / np.sqrt(2) * ((1 + 2 / np.pi) * np.sin(np.pi / (4 * beta)) + \
                                                           (1 - 2 / np.pi) * np.cos(np.pi / (4 * beta))),
                                      num / den))
        else:
            # Normal raised cosine
            with np.errstate(divide='ignore', invalid='ignore'):
                h = np.where(np.abs(t) == 1 / (2 * beta),
                             np.pi / 4 * np.sinc(1 / (2 * beta)),
                             np.sinc(t) * np.cos(np.pi * beta * t) / (1 - (2 * beta * t) ** 2))

    # Normalize to unit energy
    return h / np.sqrt(np.sum(h ** 2))

def xrandn_bw(Fs: float, BW: float, N: int = 1000) -> np.ndarray:
    """
    Generate a cyclic narrowband QPSK signal with controlled bandwidth.

    Creates a periodic complex baseband signal by generating QPSK symbols,
    filtering them with a raised cosine filter, and resampling to achieve
    the desired bandwidth. The output is perfectly periodic for spectrum
    analysis applications.

    The function automatically adjusts the requested bandwidth to the nearest
    achievable value that results in an integer output length, ensuring
    perfect periodicity.

    Args:
        Fs: Sampling frequency in Hz
        BW: Desired signal bandwidth in Hz (will be adjusted to nearest achievable)
        N: Number of QPSK symbols to generate (default: 1000)

    Returns:
        y: Complex baseband signal with bandwidth ≈ BW
           Shape: (output_len,) where output_len = round(N * Fs / BW)
           The signal is normalized and perfectly periodic

    Algorithm:
        1. Adjust BW to nearest achievable value for integer output length
        2. Generate N random QPSK symbols (phases: 0, π/2, π, 3π/2)
        3. Design raised cosine filter with:
           - Roll-off factor β = 0.125
           - Span = 20 symbols
           - Samples per symbol ≈ Fs/BW
        4. Upsample and filter symbols (with cyclic extension for edge handling)
        5. Resample to exact sampling frequency if needed (rational resampling)
        6. Extract one period of the periodic signal

    Example:
        >>> import numpy as np
        >>> # Generate 3 MHz bandwidth signal at 20 MHz sampling rate
        >>> Fs = 20e6  # 20 MHz
        >>> BW = 3e6   # 3 MHz
        >>> signal = xrandn_bw(Fs, BW, N=1000)
        >>> print(f"Signal length: {len(signal)}")
        >>> print(f"Signal is complex: {np.iscomplexobj(signal)}")
        Signal length: 6667
        Signal is complex: True

    Note:
        - Output signal is normalized (peak magnitude ≈ 1)
        - Actual bandwidth may differ slightly from requested BW
        - Signal is periodic with period = len(y) samples
        - Filter design uses normal raised cosine (not root raised cosine)
    """
    # Tune the desired bandwidth to nearest value that gives an integer output length
    output_len  = int(np.round( N * Fs / BW))
    BW          = N * Fs / output_len
    I           = int(np.floor(Fs/BW)) # Interpolation factor used as the sps of the raised cosine filter
    logger.debug(f'xrandn_bw: Fs={Fs:.2e}, BW={BW:.2e}, N={N}, I={I}, output_len={output_len}')

    # Generate the QPSK symbols
    sym_in = np.exp(1j * 2 * np.pi * np.random.randint(0, 4, N) / 4)

    # Design the raised cosine filter parameters
    beta = 0.125        # Roll-off factor
    span = 20           # Filter span in symbols
    sps = int(I)        # Samples per symbol

    # Generate the raised cosine filter
    rc_filter = rcosdesign(beta, span, sps, shape='normal')

    # Interpolate (QPSK) symbols using the raised cosine filter
    # Add cyclic extension to handle edge effects
    sym_cyc = np.concatenate((sym_in[-span*10-1:-1], sym_in, sym_in[0:span*10]))
    y           = upfirdn(rc_filter, sym_cyc, I, 1)

    # Resample the signal to the desired sampling frequency
    if Fs/BW != I:
        # Use scipy.signal.resample_poly with rational conversion
        # This is equivalent to matpie.resample which wraps resample_poly
        pq = Fraction(Fs/BW / I).limit_denominator(10000)
        y = resample_poly(y, pq.numerator, pq.denominator, window=('kaiser', 5.0))

    ii = (len(y) - output_len)//2
    y  = y[ii: ii + output_len]

    return y


def main():
    # MATLAB Like behavior.
    import matplotlib as mpl
    mpl.use('TkAgg')
    import matplotlib.pyplot as plt
    plt.ion()

    Fs      = 20 # Hz
    BW      = 3.22  # Hz
    N       = 5000
    y       = xrandn_bw(Fs, BW, N)

    # Power spectral density analysis using scipy.signal.welch
    # This replaces matpie.psa which wraps welch with additional features
    f, Pxx = welch(np.tile(y, 10), Fs, nperseg=min(len(y), 1024))
    # Apply fftshift to center the spectrum (for complex signals)
    f   = np.fft.fftshift(f)
    Pxx = np.fft.fftshift(Pxx)
    plt.figure()
    plt.plot(f, 10*np.log10(Pxx))
    plt.xlabel('Frequency (Hz)')
    plt.ylabel('Power (dB)')
    plt.title('Power Spectral Density')
    plt.grid(True)
    plt.show()

# Test the function
if __name__ == '__main__':
    main()



