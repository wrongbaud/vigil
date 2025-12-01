cap = SigrokCapture.for_uart(
    device="fx2lafw",
    rx="D0",
    baudrate=115200,
    duration="3s",
    output_csv="uart_rx.csv",
)
cap.start()
cap.wait()

