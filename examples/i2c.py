cap = SigrokCapture.for_i2c(
    device="fx2lafw",
    sda="D1",
    scl="D2",
    duration="5s",
)
cap.start()
cap.wait()

