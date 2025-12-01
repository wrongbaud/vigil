from sigrok import SigrokCapture

if __name__ == "__main__":
    channels = {
        "D0": "cs",
        "D1": "clk",
        "D2": "mosi",
        "D3": "miso",
    }

    analyzers = [
        {
            "name": "spi",
            "options": {
                "cs": "cs",
                "clk": "clk",
                "mosi": "mosi",
                "miso": "miso",
            },
        }
    ]

    cap = SigrokCapture(
        device="fx2lafw",
        channels=channels,
        analyzers=analyzers,
        samplerate="1MHz",
        duration="5s",
        output_csv="captures/spi_capture.csv",
    )

    print("Starting capture...")
    cap.start()
    print("Command:", cap.last_command())

    # Do other work while capture runs...

    ret = cap.wait()
    stdout, stderr = cap.get_stdout_stderr()

    print("Capture finished with code:", ret)
    print("STDOUT:", stdout)
    print("STDERR:", stderr)
    print("CSV written to:", cap.output_csv)

