cap = SigrokCapture.for_spi(
    device="fx2lafw",
    cs="D0",
    sclk="D1",
    mosi="D2",
    miso="D3",
    duration="2s",
)
cap.start()
cap.wait()

