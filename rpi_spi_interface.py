import spidev

class RpiSpiInterface:
    """
    Capa de abstracción SPI nativa para conectar chips de Trinamic 
    directamente a una Raspberry Pi usando PyTrinamic.
    """
    def __init__(self, bus=0, device=0, max_speed_hz=1000000):
        self.spi = spidev.SpiDev()
        self.spi.open(bus, device)
        self.spi.max_speed_hz = max_speed_hz
        self.spi.mode = 3

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.close()

    def close(self):
        self.spi.close()

    def send_datagram(self, datagram, length):
            """
            Método requerido por la clase TMCIc de PyTrinamic.
            Maneja correctamente el Pipeline Delay de 1 datagrama de Trinamic.
            """
            # Creamos dos listas independientes a partir del datagrama original
            msg_request = list(datagram)
            msg_clock_out = list(datagram) 

            # Operación de ESCRITURA (El bit más significativo de la dirección es 1)
            if msg_request[0] & 0x80:
                self.spi.xfer2(msg_request)
                return bytes([0] * length)
                
            # Operación de LECTURA (El bit más significativo es 0)
            else:
                # 1. Transferencia 1: Pedimos el registro (msg_request mutará con basura)
                self.spi.xfer2(msg_request)
                
                # 2. Transferencia 2: Volvemos a mandar la copia limpia para extraer el dato real
                response = self.spi.xfer2(msg_clock_out)
                
                return bytes(response)