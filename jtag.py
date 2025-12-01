from sigrok import SigrokCapture

cap = SigrokCapture.for_jtag(
    device="fx2lafw",
    tck="D0",
    tms="D1",
    tdi="D2",
    tdo="D3",
    duration="1s",
)

print("Starting capture...")
cap.start()
print("Command:", cap.last_command())
ret = cap.wait()
stdout, stderr = cap.get_stdout_stderr()

print("Capture finished with code:", ret)
print("STDOUT:", stdout)
print("STDERR:", stderr)
print("CSV written to:", cap.output_csv)

