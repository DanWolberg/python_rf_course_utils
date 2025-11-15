from PyQt6.QtGui import QAction
from PyQt6.QtWidgets import QComboBox, QCheckBox, QSlider, QPushButton, QSpinBox, QLineEdit, QDoubleSpinBox, QDial, \
    QProgressBar, QLCDNumber, QRadioButton


class h_gui:
    """
    PyQt6 widget handler for simplified signal/value management.

    Provides a unified interface for connecting callbacks and managing values
    across different PyQt6 widget types. Automatically detects appropriate signals
    based on widget type and handles value getting/setting with type conversion.

    Supported Widgets:
        - QComboBox: currentIndexChanged signal, index values
        - QCheckBox/QRadioButton: stateChanged/toggled signals, boolean values
        - QSlider/QSpinBox/QDoubleSpinBox/QDial: valueChanged signal, numeric values
        - QPushButton: clicked signal (or toggled for checkable buttons)
        - QLineEdit: editingFinished signal, text/typed values
        - QAction: triggered signal
        - QProgressBar/QLCDNumber: display-only widgets

    Features:
        - Automatic signal detection based on widget type
        - Signal blocking during programmatic value changes
        - Type persistence (remembers first value type set)
        - Callback triggering control
        - Method calling with signal blocking

    Example:
        >>> from PyQt6.QtWidgets import QPushButton, QSlider
        >>>
        >>> # Simple button handler
        >>> def on_click():
        ...     print("Button clicked!")
        >>> button = QPushButton("Click me")
        >>> btn_handler = h_gui(button, on_click)
        >>>
        >>> # Slider with value tracking
        >>> def on_slider_change():
        ...     value = slider_handler.get_val()
        ...     print(f"Slider value: {value}")
        >>> slider = QSlider()
        >>> slider_handler = h_gui(slider, on_slider_change)
        >>> slider_handler.set_val(50)  # Set value without triggering callback
        >>> slider_handler.set_val(75, is_callback=True)  # Set and trigger callback

    Attributes:
        obj: The PyQt6 widget being wrapped
        callback: Function to call when widget signal is emitted
        event: Signal name (auto-detected or user-specified)
        val_type: Type of the value (set on first set_val call)
    """

    def __init__(self, obj, callback, event=None):
        """
        Initialize widget handler.

        Args:
            obj: PyQt6 widget object to wrap
            callback: Callback function to connect to widget signal (can be None)
            event: Optional explicit signal name (auto-detected if None)

        Raises:
            ValueError: If widget type is not supported and event is None
        """
        self.obj        = obj
        self.callback   = callback
        self.val_type   = None

        if self.callback is not None:
            if event is None:
                if isinstance(obj, QComboBox):
                    self.event = "currentIndexChanged"
                elif isinstance(obj, QCheckBox):
                    self.event = "stateChanged"
                elif isinstance(obj,QRadioButton):
                    self.event = "toggled"
                elif isinstance(obj, (QSlider, QSpinBox, QDoubleSpinBox,QDial)):
                    self.event = "valueChanged"
                elif isinstance(obj, QPushButton):
                    self.event = "clicked"
                elif isinstance(obj, QAction):
                    self.event = "triggered"
                elif isinstance(obj, QLineEdit):
                    self.event = "editingFinished"
                else:
                    # Report an error
                    self.event = None
                    raise ValueError(f"Error: Unknown widget type {obj}")
            else:
                self.event = event

            getattr(self.obj, self.event).connect(self.callback)

    def set_val(self, value, is_callback=False):
        """
        Set widget value with optional callback triggering.

        Args:
            value: Value to set (type depends on widget)
            is_callback: If True, emit signal after setting value (default: False)

        Note:
            The value type is remembered on first call and enforced thereafter.
            Signals are automatically blocked during value setting unless is_callback=True.
        """
        # if the value type is not set, set it to the type of the value
        # done only once (the first time the value is set i.e. on first load)
        if self.val_type is None:
            self.val_type = type(value)
        else:
            value = self.val_type(value)

        # read the blockSignal state
        block_state = self.obj.signalsBlocked()
        # block the signal for all widgets
        callback_is_called = True
        if not is_callback:
            self.obj.blockSignals(True)
        # update the value (TBD need to cover all widgets)
        if isinstance(self.obj, QComboBox):
            self.obj.setCurrentIndex(value)
        elif isinstance(self.obj, QCheckBox):
            self.obj.setChecked(value)
        elif isinstance(self.obj, QRadioButton):
            self.obj.setChecked(value)
            callback_is_called = False
        elif isinstance(self.obj, QSlider):
            self.obj.setValue(value)
        elif isinstance(self.obj, QDial):
            self.obj.setValue(value)
            callback_is_called = False
        elif isinstance(self.obj, (QSpinBox, QDoubleSpinBox)):
            self.obj.setValue(value)
            callback_is_called = False
        elif isinstance(self.obj, QLCDNumber):
            self.obj.display(value)
        elif isinstance(self.obj, QPushButton):
            # if pushButton is used as a checkable button
            if self.obj.isCheckable():
                callback_is_called = False
                self.obj.setChecked(value)
        elif isinstance(self.obj, QProgressBar):
            self.obj.setValue(value)
            callback_is_called = False
        else: #  isinstance(self.obj, QLineEdit):
            self.obj.setText(str(value))
            callback_is_called = False

        if is_callback and not callback_is_called:
            try:
                getattr(self.obj,self.event).emit()
            except TypeError:
                # Some signals require arguments (e.g., valueChanged(int))
                getattr(self.obj,self.event).emit(value)

        # restore the blockSignal state
        self.obj.blockSignals(block_state)

    def call_widget_method(self, method, is_callback=False, *args):
        """
        Call a widget method with signals blocked, optionally emit signal after.

        Args:
            method: Method name to call on the widget (string)
            is_callback: If True, emit signal after method call (default: False)
            *args: Arguments to pass to the method

        Returns:
            Return value from the called method

        Example:
            >>> combo_handler = h_gui(combo_box, on_change)
            >>> combo_handler.call_widget_method('addItem', False, 'New Item')
        """
        # read the blockSignal state
        block_state = self.obj.signalsBlocked()

        # block the signal for all widgets
        self.obj.blockSignals(True)
        # call
        r = getattr(self.obj, method)(*args)
        if is_callback:
            getattr(self.obj,self.event).emit()

        # restore the blockSignal state
        self.obj.blockSignals(block_state)

        return r

    def get_val(self):
        """
        Get current widget value.

        Returns:
            Widget value with appropriate type:
            - QComboBox: current index (int)
            - QCheckBox/QRadioButton: checked state (bool)
            - QSlider/QSpinBox/QDoubleSpinBox/QDial: current value (int/float)
            - QLineEdit: text (str or converted type if val_type was set)
            - QPushButton (checkable): checked state (bool)
        """
        if isinstance(self.obj, QComboBox):
            return self.obj.currentIndex()
        elif isinstance(self.obj, (QCheckBox,QRadioButton)):
            return self.obj.isChecked()
        elif isinstance(self.obj, (QSlider, QSpinBox, QDoubleSpinBox,QDial, QProgressBar)):
            return self.obj.value()
        elif isinstance(self.obj, QPushButton):
            if self.obj.isCheckable():
                return self.obj.isChecked()
        else: #  isinstance(self.obj, QLineEdit):
            if self.val_type is None:
                return self.obj.text()
            else:
                return self.val_type(self.obj.text())

    def emit(self):
        """
        Manually emit the widget's signal.

        Useful for programmatically triggering callbacks.
        """
        getattr(self.obj,self.event).emit()
