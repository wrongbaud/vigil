cap = SigrokCapture.for_swd(
    device="fx2lafw",
    swclk="D0",
    swdio="D1",
    duration="1s",
)
cap.start()
cap.wait()

