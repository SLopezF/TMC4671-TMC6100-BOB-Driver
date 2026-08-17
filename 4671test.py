import time
import struct
from rpi_spi_interface import RpiSpiInterface

# Importamos las clases de los integrados
from pytrinamic.ic.TMC4671 import TMC4671
from pytrinamic.ic.TMC6100 import TMC6100
from pytrinamic.helpers import BitField  # <--- Fundamental para operar sobre bits (FIELDS)

# ------------------------------------------------------------------
# ABSTRACCIÓN: Clase TMC6100 con soporte nativo SPI y BitFields
# ------------------------------------------------------------------
class SPI_TMC6100(TMC6100):
    def __init__(self, connection):
        super().__init__()
        self._connection = connection

    def write_register(self, register_address, value):
        datagram = struct.pack(">BI", register_address | 0x80, value & 0xFFFFFFFF)
        self._connection.send_datagram(datagram, 5)

    def read_register(self, register_address):
        datagram = struct.pack(">BI", register_address & 0x7F, 0)
        reply = self._connection.send_datagram(datagram, 5)
        values = struct.unpack(">BI", reply)
        return values[1]

    # Agregamos la capacidad de escribir y leer "FIELDS" (bits específicos)
    def write_register_field(self, field, value):
        return self.write_register(field[0], BitField.field_set(self.read_register(field[0]),
                                                                field[1], field[2], value))

    def read_register_field(self, field):
        return BitField.field_get(self.read_register(field[0]), field[1], field[2])
# ------------------------------------------------------------------

print("Inicializando buses SPI en RPi 5...")

# 1. Conexión física
spi_4671 = RpiSpiInterface(bus=0, device=0) # CE0
spi_6100 = RpiSpiInterface(bus=0, device=1) # CE1

try:
    # 2. Reemplazamos los "_eval" oficiales por nuestros objetos inyectados con SPI
    mc_eval = TMC4671(connection=spi_4671)
    drv_eval = SPI_TMC6100(connection=spi_6100)

    # ====================================================================
    # A partir de acá, el código es 100% idéntico al oficial de PyTrinamic
    # ====================================================================

    # Configure TMC6100 pwm for use with TMC4671 (disable singleline)
    drv_eval.write_register_field(TMC6100.FIELD.SINGLELINE, 0)

    # Configure TMC4671 for a BLDC motor in open loop mode
    # Motor type & PWM configuration
    mc_eval.write_register_field(TMC4671.FIELD.MOTOR_TYPE, TMC4671.ENUM.MOTOR_TYPE_BLDC)
    mc_eval.write_register_field(TMC4671.FIELD.N_POLE_PAIRS, 4)
    mc_eval.write_register(TMC4671.REG.PWM_POLARITIES, 0x00000000)
    mc_eval.write_register(TMC4671.REG.PWM_MAXCNT, int(0x00000F9F))
    mc_eval.write_register(TMC4671.REG.PWM_BBM_H_BBM_L, 0x00001414)
    mc_eval.write_register_field(TMC4671.FIELD.PWM_CHOP, TMC4671.ENUM.PWM_CENTERED_FOR_FOC)
    mc_eval.write_register_field(TMC4671.FIELD.PWM_SV, 1)

    # Open loop settings
    mc_eval.write_register(TMC4671.REG.OPENLOOP_MODE, 0x00000000)
    mc_eval.write_register(TMC4671.REG.OPENLOOP_ACCELERATION, 100)

    # Feedback selection
    mc_eval.write_register(TMC4671.REG.PHI_E_SELECTION, TMC4671.ENUM.PHI_E_OPEN_LOOP)
    mc_eval.write_register(TMC4671.REG.UQ_UD_EXT, 2000)

    # ===== Open loop test drive =====

    # Switch to open loop velocity mode
    mc_eval.write_register(TMC4671.REG.MODE_RAMP_MODE_MOTION, TMC4671.ENUM.MOTION_MODE_UQ_UD_EXT)

    # Rotate right
    print("Rotate right...")
    mc_eval.write_register(TMC4671.REG.OPENLOOP_VELOCITY_TARGET, 200)
    print(hex(mc_eval.read_register(TMC4671.REG.OUTPUTS_RAW))) # Esto debería leerlo a 25KHz (O 50KHz segun Nyquist)
    time.sleep(3)

    # Rotate left
    print("Rotate left...")
    mc_eval.write_register(TMC4671.REG.OPENLOOP_VELOCITY_TARGET, -200)
    time.sleep(6)

    # Stop
    print("Stop...")
    mc_eval.write_register(TMC4671.REG.OPENLOOP_VELOCITY_TARGET, 0)
    time.sleep(3)

    # Unpower
    print("Unpowered...")
    mc_eval.write_register(TMC4671.REG.UQ_UD_EXT, 0)

except Exception as e:
    print(f"Ocurrió un error: {e}")

finally:
    print("\nCerrando SPI...")
    spi_4671.close()
    spi_6100.close()
    print("Ready.")