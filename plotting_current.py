import matplotlib.pyplot as plt
import time
import serial
import numpy as np

class Keithley6485:
    """Class for reading Keithley 6485 Picoammeter via serial USB connection"""
    
    def __init__(self, port, baudrate, timeout):
        """
        Initialize connection to Keithley 6485
        
        Args:
            port: Serial port path
            baudrate: Communication speed (default 9600)
            timeout: Read timeout in seconds
        """
        self.port = port
        self.baudrate = baudrate
        self.timeout = timeout
        self.serial = None
        
    def connect(self):
        """Establish serial connection"""
        try:
            self.serial = serial.Serial(
                port=self.port,
                baudrate=self.baudrate,
                timeout=self.timeout
            )
            time.sleep(0.2)  # Allow connection to stabilize
            print(f"Connected to {self.port}")
            return True
        except serial.SerialException as e:
            print(f"Failed to connect: {e}")
            return False
    
    def disconnect(self):
        """Close serial connection"""
        if self.serial and self.serial.is_open:
            self.serial.close()
            print("Disconnected")
    
    def write(self, command):
        """
        Send command to device
        
        Args:
            command: SCPI command string (without newline)
        """
        if not self.serial or not self.serial.is_open:
            raise Exception("Not connected to device")
        
        cmd = f"{command}\n"
        self.serial.write(cmd.encode('ascii'))
        time.sleep(0.1)
    
    def write_read(self, command):
        """
        Send command and read response
        
        Args:
            command: SCPI command string (without newline)
            
        Returns:
            Response string from device
        """
        if not self.serial or not self.serial.is_open:
            raise Exception("Not connected to device")
        
        cmd = f"{command}\n"
        self.serial.write(cmd.encode('ascii'))
        time.sleep(0.1)
        
        response = self.serial.readline().decode('ascii').strip()
        
        # Handle incomplete reads (check for line feed character)
        if response and ord(response[-1]) != 10:
            while self.serial.in_waiting > 0:
                self.serial.read(1)
        
        return response
    
    def get_status(self):
        """
        Read comprehensive status from Keithley 6485
        
        Returns:
            Dictionary containing device status information
        """
        status = {}
        
        try:
            # Device identification
            idn = self.write_read("*IDN?")
            status['identification'] = idn
            print(f"Device ID: {idn}")

            # Auto zero status
            # auto_zero = self.write_read("SYST:AZER:STAT?")
            # print(f"Auto Zero: {'ON' if int(auto_zero) else 'OFF'}")
            # status['auto_zero'] = int(auto_zero)

            # # Zero correct status
            # zero_correct = self.write_read("SYST:ZCOR?")
            # status['zero_correct'] = int(zero_correct)
            # print(f"Zero Correct: {'ON' if int(zero_correct) else 'OFF'}")
            
            # # Current range
            # current_range = self.write_read("SENS:CURR:RANG?")
            # status['range'] = float(current_range)
            # print(f"Range: {current_range} A")
            
            # # Auto range status
            # auto_range = self.write_read("SENS:CURR:RANG:AUTO?")
            # status['auto_range'] = int(auto_range)
            # print(f"Auto Range: {'ON' if int(auto_range) else 'OFF'}")
            
            # Integration rate (NPLC - Number of Power Line Cycles)
            # integration_rate = self.write_read("SENS:CURR:NPLC?")
            # status['integration_rate'] = float(integration_rate)
            # print(f"Integration Rate: {integration_rate} PLC")
            
            # # Status byte
            # status_byte = self.write_read("*STB?")
            # status['status_byte'] = int(status_byte)
            # print(f"Status Byte: {status_byte}")
            # Check for errors
            # error = self.write_read("SYST:ERR?")
            # status['error'] = error
            # if not error.startswith("0,"):
            #     print(f"Error: {error}")

            # Set ARM:COUNT to 1 before reading
            self.write("SYST:ZCH OFF")
            print("Zero Check: OFF")
            self.write("ARM:COUNT 1")
            current_str = self.write_read("READ?")
            current_value = current_str.split(',')[0].replace('A', '')
            print(f"Current: {current_value} A")
            status['current'] = float(current_value)
            
            return status
            
        except Exception as e:
            print(f"Error reading status: {e}")
            return None

def plot_current_realtime(keithley, duration, interval):
    """
    Plot current as a function of time in real time.
    Args:
        keithley: Keithley6485 instance
        duration: Total time to plot (seconds)
        interval: Time between readings (seconds)
    """
    times = []
    currents = []
    plt.ion()
    fig, ax = plt.subplots()
    fig.subplots_adjust(left=0.18)
    line, = ax.plot([], [], 'b-')
    ax.set_xlabel('Time (s)')
    ax.set_ylabel('Current (A)')
    # ax.set_title('Keithley 6485 Current vs Time')
    start_time = time.time()
    try:
        while time.time() - start_time < duration:
            elapsed = int(time.time() - start_time)
            if elapsed % 60 == 0:
                print(elapsed)
            t = time.time() - start_time
            keithley.write("SYST:ZCH OFF")
            # keithley.write("ARM:COUNT 1")
            current_str = keithley.write_read("READ?")
            current_value = float(current_str.split(',')[0].replace('A', ''))
            times.append(t)
            currents.append(current_value)
            line.set_data(times, currents)
            ax.relim()
            ax.autoscale_view()
            plt.draw()
            plt.pause(0.01)
            time.sleep(interval)
    except KeyboardInterrupt:
        print("Stopped by user.")
    plt.ioff()
    coeffs = np.polyfit(times, currents, 1)
    fit_y = np.polyval(coeffs, times)
    ax.plot(times, fit_y, 'r--', label=f'Fit: y={coeffs[0]:.2e}*t+{coeffs[1]:.2e}')
    ax.legend()
    print(f"Linear fit: y = {coeffs[0]:.3e} * t + {coeffs[1]:.3e}")

    plt.savefig("current_vs_time.png", dpi=300, bbox_inches='tight')
    plt.show()

# Usage in main()
def main():
    print("\n" + "="*60)
    # keithley = Keithley6485(port="/dev/tty.usbserial-120", baudrate=9600)
    keithley = Keithley6485(port="/dev/ttyUSB0", baudrate=9600)
    if not keithley.connect():
        print("Failed to connect to device")
        return
    try:
        print("\n" + "="*60)
        print("Plotting Keithley 6485 Current in Real Time")
        plot_current_realtime(keithley, duration=1000, interval=1.0)
    finally:
        print("Disconnecting from device.")
        keithley.disconnect()

if __name__ == "__main__":
    main()