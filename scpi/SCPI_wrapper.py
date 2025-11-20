import logging
import sys
import time
import pyvisa
import pyvisa_py

class SCPIWrapper:
    """
    SCPI instrument wrapper with automatic error checking and logging.

    Provides a convenient interface for SCPI instrument communication with:
    - Automatic SCPI error queue monitoring after each command
    - Type conversion for query responses (str, float, int)
    - Connection retry logic via factory method
    - Comprehensive logging of all operations
    - Exception handling for communication errors

    The wrapper maintains backward compatibility while adding enhanced features
    for robust instrument control in lab automation scenarios.

    Example:
        >>> import logging
        >>> logger = logging.getLogger(__name__)
        >>>
        >>> # Connect using factory method with retry logic
        >>> rm, sa = SCPIWrapper.connect('192.168.1.105', logger, name='SA')
        >>> if sa is None:
        ...     print("Connection failed")
        ...     exit(1)
        >>>
        >>> # Write commands with automatic error checking
        >>> sa.write("*RST")
        >>> sa.write("FREQ:CENT 1GHz")
        >>>
        >>> # Query with type conversion
        >>> success, freq = sa.query("FREQ:CENT?", expected_type=float)
        >>> if success:
        ...     print(f"Center frequency: {freq} Hz")
        >>>
        >>> # Close connections
        >>> sa.instr.close()
        >>> rm.close()

    Attributes:
        instr   : PyVISA instrument object (raw VISA resource)
        log     : Python logging.Logger object for operation logging
        name    : Instrument identifier used in log messages
    """

    def __init__(self, instr, log, name='SA'):
        """
        Initialize SCPI wrapper.

        Note: Prefer using the SCPIWrapper.connect() factory method instead
        of directly instantiating this class, as it provides connection retry
        logic and automatic IDN verification.

        Args:
            instr: PyVISA instrument object (from rm.open_resource())
            log: Python logging.Logger object
            name: Instrument name for logging purposes (default: 'SA')
        """
        self.instr          = instr
        self.log            = log
        self.name        = name

    def write(self, cmd: str, check_errors=True):
        """
        Write SCPI command with optional error checking.

        Args:
            cmd: SCPI command string
            check_errors: If True, check SCPI error queue after write

        Returns:
            bool: True if successful (no errors), False otherwise
        """
        if self.instr is None:
            return False

        try:
            # Add logging to the write command (Debug Level)
            self.log.debug(f"{self.name}: Write: {cmd}")
            self.instr.write(cmd)

            # Check for errors if requested
            if check_errors:
                e = self.instr.query('SYST:ERR?').strip().split(',')
                if int(e[0]) != 0:
                    self.log.error(f"{self.name}: Error after '{cmd}': {e[1]}")
                    return False

            return True

        except pyvisa.errors.VisaIOError as e:
            self.log.error(f"{self.name}: Communication error writing '{cmd}': {e}")
            return False
        except Exception as e:
            self.log.error(f"{self.name}: Unexpected error writing '{cmd}': {e}")
            return False

    def query(self, cmd: str, expected_type=str, check_errors=True):
        """
        Query instrument with optional error checking and type conversion.

        Args:
            cmd: SCPI query command
            expected_type: Expected return type (str, float, int)
            check_errors: If True, check SCPI error queue after query

        Returns:
            For backward compatibility:
            - If expected_type is str: returns string or None on error
            - If expected_type is float/int: returns tuple (success: bool, value)
        """
        if self.instr is None:
            if expected_type == str:
                return None
            else:
                return False, None

        try:
            # Add logging to the query command (Debug Level)
            self.log.debug(f"{self.name}: Query: {cmd}")
            ans = self.instr.query(cmd).strip()

            # Check for errors if requested
            if check_errors:
                e = self.instr.query('SYST:ERR?').strip().split(',')
                if int(e[0]) != 0:
                    self.log.error(f"{self.name}: Error after '{cmd}': {e[1]}")
                    if expected_type == str:
                        return None
                    else:
                        return False, None

            # Type conversion
            if expected_type == float:
                return True, float(ans)
            elif expected_type == int:
                return True, int(ans)
            else:
                return ans

        except pyvisa.errors.VisaIOError as e:
            self.log.error(f"{self.name}: Communication error querying '{cmd}': {e}")
            if expected_type == str:
                return None
            else:
                return False, None
        except ValueError as e:
            self.log.error(f"{self.name}: Value conversion error for '{cmd}': {e}, response='{ans}'")
            if expected_type == str:
                return None
            else:
                return False, None
        except Exception as e:
            self.log.error(f"{self.name}: Unexpected error querying '{cmd}': {e}")
            if expected_type == str:
                return None
            else:
                return False, None

    @classmethod
    def connect(cls, ip, log, name='SA', max_retries=3, retry_delay=1.0, timeout_ms=10000):
        """
        Factory method to connect to an instrument with retry logic.

        Args:
            ip          : IP address of the instrument
            log         : Logger object
            name        : Instrument name for logging
            max_retries : Maximum number of connection attempts
            retry_delay : Delay between retries in seconds
            timeout_ms  : VISA timeout in milliseconds

        Returns:
            tuple       : (rm: ResourceManager or None, wrapper: SCPIWrapper or None)
        """
        for attempt in range(1, max_retries + 1):
            try:
                rm = pyvisa.ResourceManager('@py')
                instr = rm.open_resource(f'TCPIP0::{ip}::inst0::INSTR')

                # Set reasonable timeout
                instr.timeout = timeout_ms

                # Verify connection
                idn         = instr.query("*IDN?").strip()
                idn_parts   = idn.split(',')[0:3]
                idn_short   = ', '.join(idn_parts)
                log.info(f'Connected to {idn_short}')

                # Create and return wrapper
                wrapper = cls(instr, log, name)
                return rm, wrapper

            except pyvisa.errors.VisaIOError as e:
                if attempt < max_retries:
                    log.warning(f'Connection attempt {attempt} failed, retrying in {retry_delay}s...')
                    time.sleep(retry_delay)
                else:
                    log.error(f'Failed to connect to instrument at {ip} after {max_retries} attempts: {e}')
                    return None, None

            except Exception as e:
                log.error(f'Unexpected error during connection: {e}')
                return None, None

        return None, None
