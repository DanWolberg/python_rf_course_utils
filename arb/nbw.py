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
from scipy.signal import upfirdn, resample_poly, welch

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

def xrandn_bw(Fs: float, BW: float, N: int = 1000)->Tuple[np.ndarray, np.ndarray]:
    '''
    Generate a cyclic narrow band (controlled) signal. Neares BW possible to the desired BW
    '''
    # Tune the desired bandwidth to nearest value that gives an integer output length
    output_len  = int(np.round( N * Fs / BW))
    BW          = N * Fs / output_len
    I           = int(np.floor(Fs/BW)) # Interpolation factor used as the sps of the raised cosine filter
    print(f'Fs = {Fs}, BW = {BW}, N = {N}, I = {I}, output_len = {output_len}')
    # Generate the QPSK symbols
    sym_in      = np.exp(1j * 2 * np.pi * np.random.randint(0, 4, N) / 4)
    # Interpolate the symbols by I by using the raised cosine filter
    # Design the raised cosine filter
    # Generate the raised cosine filter
    rc_filter   = rcosdesign(beta:=0.125, span:=20, sps:=int(I), shape='normal')

    # Interpolate (QPSK) symbols using the raised cosine filter
    sym_cyc     = np.concatenate((sym_in[-span*10-1:-1], sym_in, sym_in[0:span*10]))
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



