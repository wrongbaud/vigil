import subprocess
import shlex
from pathlib import Path
from typing import Dict, List, Optional


class SigrokCapture:
    """
    Simple wrapper around `sigrok-cli` to run captures in the background and
    export decoded traffic to a CSV file.

    Requirements:
        - `sigrok-cli` must be installed and in PATH.

    Example:
        channels = {
            "D0": "cs",
            "D1": "sclk",
            "D2": "mosi",
            "D3": "miso",
        }

        analyzers = [
            {
                "name": "spi",
                "options": {
                    "cs": "D0",
                    "sclk": "D1",
                    "mosi": "D2",
                    "miso": "D3",
                },
            }
        ]

        cap = SigrokCapture(
            device="fx2lafw",
            channels=channels,
            analyzers=analyzers,
            samplerate="1MHz",
            duration="5s",
            output_csv="capture_spi.csv",
        )

        cap.start()  # non-blocking
        # ... do other stuff ...
        cap.wait()   # block until finished
    """

    def __init__(
        self,
        device: str,
        channels: Optional[Dict[str, str]] = None,
        analyzers: Optional[List[Dict]] = None,
        samplerate: Optional[str] = None,
        duration: Optional[str] = None,
        samples: Optional[int] = None,
        output_csv: str = "capture.csv",
        sigrok_path: str = "sigrok-cli",
        extra_args: Optional[List[str]] = None,
    ) -> None:
        """
        :param device:      Sigrok device driver string, e.g. "fx2lafw", "saleae-logic16", "demo"
        :param channels:    Dict mapping physical channels to names, e.g. {"D0": "cs", "D1": "sclk"}
                            These are passed as: -C D0=cs,D1=sclk,...
        :param analyzers:   List of analyzers with options, e.g.:
                                [
                                  {"name": "spi",
                                   "options": {"cs": "D0", "sclk": "D1", "mosi": "D2", "miso": "D3"}}
                                ]
                            Which becomes: -P spi:cs=D0:sclk=D1:mosi=D2:miso=D3
        :param samplerate:  Samplerate string, e.g. "1MHz", "10MHz"
        :param duration:    Capture duration, e.g. "5s" (mutually exclusive with `samples`)
        :param samples:     Number of samples to capture (mutually exclusive with `duration`)
        :param output_csv:  Path to CSV file for decoded output.
        :param sigrok_path: Path or name of the `sigrok-cli` binary.
        :param extra_args:  Extra CLI args to append (list of strings).
        """
        self.device = device
        self.channels = channels or {}
        self.analyzers = analyzers or []
        self.samplerate = samplerate
        self.duration = duration
        self.samples = samples
        self.output_csv = Path(output_csv)
        self.sigrok_path = sigrok_path
        self.extra_args = extra_args or []

        self._process: Optional[subprocess.Popen] = None
        self._last_cmd: Optional[List[str]] = None

    # --------------------------------------------------------------------- #
    # Public API
    # --------------------------------------------------------------------- #
    def start(self) -> None:
        """
        Build the sigrok-cli command and launch it in the background.
        """
        if self._process is not None and self.is_running():
            raise RuntimeError("Capture is already running")

        cmd = self._build_command()
        self._last_cmd = cmd

        # Ensure output directory exists
        if self.output_csv.parent:
            self.output_csv.parent.mkdir(parents=True, exist_ok=True)

        # Start non-blocking
        self._process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )

    def is_running(self) -> bool:
        """
        Check if the capture process is still running.
        """
        if self._process is None:
            return False
        return self._process.poll() is None

    def stop(self) -> None:
        """
        Terminate the capture if it is running.
        """
        if self._process is not None and self.is_running():
            self._process.terminate()
            try:
                self._process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self._process.kill()

    def wait(self, timeout: Optional[float] = None) -> int:
        """
        Block until the capture is finished or timeout expires.

        :return: Process return code.
        """
        if self._process is None:
            raise RuntimeError("Capture has not been started")

        return self._process.wait(timeout=timeout)

    def get_stdout_stderr(self) -> (str, str):
        """
        Retrieve stdout and stderr from the sigrok process (after it exits).
        """
        if self._process is None:
            raise RuntimeError("Capture has not been started")

        stdout, stderr = self._process.communicate()
        return stdout, stderr

    def last_command(self) -> Optional[str]:
        """
        Return the last constructed command as a shell-escaped string.
        """
        if self._last_cmd is None:
            return None
        return " ".join(shlex.quote(part) for part in self._last_cmd)

    # --------------------------------------------------------------------- #
    # Internal helpers
    # --------------------------------------------------------------------- #

        # ------------------------------------------------------------------ #
    # Convenience constructors
    # ------------------------------------------------------------------ #

    @classmethod
    def for_uart(
        cls,
        device: str,
        rx: str,
        tx: Optional[str] = None,
        baudrate: Optional[int] = None,
        samplerate: str = "4MHz",
        duration: Optional[str] = None,
        samples: Optional[int] = None,
        output_csv: str = "uart.csv",
    ):
        """
        UART capture helper.

        rx: logic channel for RX input
        tx: logic channel for TX input (optional)
        baudrate: if provided, passed to analyzer
        """
        channels = {"RX": rx}
        if tx:
            channels["TX"] = tx

        analyzer_options = {"rx": rx}
        if tx:
            analyzer_options["tx"] = tx
        if baudrate:
            analyzer_options["baudrate"] = baudrate

        analyzers = [
            {"name": "uart", "options": analyzer_options}
        ]

        return cls(
            device=device,
            channels=channels,
            analyzers=analyzers,
            samplerate=samplerate,
            duration=duration,
            samples=samples,
            output_csv=output_csv,
        )

    @classmethod
    def for_i2c(
        cls,
        device: str,
        sda: str,
        scl: str,
        samplerate: str = "4MHz",
        duration: Optional[str] = None,
        samples: Optional[int] = None,
        output_csv: str = "i2c.csv",
    ):
        """
        I²C capture helper.
        """
        channels = {"SDA": sda, "SCL": scl}

        analyzers = [
            {
                "name": "i2c",
                "options": {
                    "sda": sda,
                    "scl": scl,
                },
            }
        ]

        return cls(
            device=device,
            channels=channels,
            analyzers=analyzers,
            samplerate=samplerate,
            duration=duration,
            samples=samples,
            output_csv=output_csv,
        )

    @classmethod
    def for_spi(
        cls,
        device: str,
        cs: str,
        sclk: str,
        mosi: str,
        miso: str,
        samplerate: str = "10MHz",
        duration: Optional[str] = None,
        samples: Optional[int] = None,
        output_csv: str = "spi.csv",
    ):
        """
        SPI capture helper.
        """
        channels = {
            "CS": cs,
            "SCLK": sclk,
            "MOSI": mosi,
            "MISO": miso,
        }

        analyzers = [
            {
                "name": "spi",
                "options": {
                    "cs": cs,
                    "sclk": sclk,
                    "mosi": mosi,
                    "miso": miso,
                },
            }
        ]

        return cls(
            device=device,
            channels=channels,
            analyzers=analyzers,
            samplerate=samplerate,
            duration=duration,
            samples=samples,
            output_csv=output_csv,
        )

    @classmethod
    def for_jtag(
        cls,
        device: str,
        tck: str,
        tms: str,
        tdi: Optional[str] = None,
        tdo: Optional[str] = None,
        samplerate: str = "8MHz",
        duration: Optional[str] = None,
        samples: Optional[int] = None,
        output_csv: str = "jtag.csv",
    ):
        """
        Basic JTAG capture helper.
        Sigrok has limited JTAG analyzers, but this creates a structured capture.
        """
        channels = {tck:"TCK", tms: "TMS"}
        if tdi:
            channels[tdi] = "TDI"
        if tdo:
            channels[tdo] = "TDO"

        # Sigrok does NOT ship with a universal JTAG analyzer.
        # However, "jtag" exists in some builds → we prepare a generic config.
        analyzer_options = {"tck": "TCK", "tms": "TMS"}
        if tdi:
            analyzer_options["tdi"] = "TDI"
        if tdo:
            analyzer_options["tdo"] = "TDO"

        analyzers = [
            {"name": "jtag", "options": analyzer_options}
        ]

        return cls(
            device=device,
            channels=channels,
            analyzers=analyzers,
            samplerate=samplerate,
            duration=duration,
            samples=samples,
            output_csv=output_csv,
        )

    @classmethod
    def for_swd(
        cls,
        device: str,
        swclk: str,
        swdio: str,
        samplerate: str = "10MHz",
        duration: Optional[str] = None,
        samples: Optional[int] = None,
        output_csv: str = "swd.csv",
    ):
        """
        SWD (ARM Serial Wire Debug) capture helper.
        Sigrok does not ship a formal SWD analyzer — this sets up inputs cleanly.
        """
        channels = {"SWCLK": swclk, "SWDIO": swdio}

        analyzers = [
            {
                "name": "swd",
                "options": {
                    "swclk": swclk,
                    "swdio": swdio,
                },
            }
        ]

        return cls(
            device=device,
            channels=channels,
            analyzers=analyzers,
            samplerate=samplerate,
            duration=duration,
            samples=samples,
            output_csv=output_csv,
        )

    def _build_command(self) -> List[str]:
        cmd: List[str] = [self.sigrok_path]

        # Device
        cmd += ["-d", self.device]

        # Config (e.g., samplerate)
        if self.samplerate:
            cmd += ["-c", f"samplerate={self.samplerate}"]

        # Channels mapping: -C D0=cs,D1=sclk,...
        if self.channels:
            channel_str = ",".join(f"{ch}={name}" for ch, name in self.channels.items())
            cmd += ["-C", channel_str]

        # Analyzers: -P spi:cs=D0:sclk=D1:mosi=D2:miso=D3 ...
        for analyzer in self.analyzers:
            name = analyzer["name"]
            options = analyzer.get("options", {})
            if options:
                opt_parts = [f"{k}={v}" for k, v in options.items()]
                analyzer_str = f"{name}:" + ":".join(opt_parts)
            else:
                analyzer_str = name
            cmd += ["-P", analyzer_str]

        # Capture length: duration *or* samples
        if self.duration and self.samples:
            raise ValueError("Specify only one of 'duration' or 'samples', not both")

        if self.duration:
            # e.g. "5s"
            cmd += ["--time", self.duration]
        elif self.samples:
            cmd += ["-n", str(self.samples)]

        # Output format and file
        cmd += ["-O", "csv", "-o", str(self.output_csv)]

        # Any extra args
        cmd += self.extra_args

        return cmd

