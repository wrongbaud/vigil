from sigrok import SigrokCapture

cap = SigrokCapture.for_jtag(
    device="fx2lafw",
    tck="D0",
    tms="D1",
    tdi="D2",
    tdo="D3",
    duration="5s",
)
cap.start()
cap.wait()

