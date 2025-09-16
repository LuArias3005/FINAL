import machine
import time
from machine import Pin, ADC, PWM, TouchPad
from time import sleep

# Semáforo 1
semaforo1_rojo = machine.Pin(0, machine.Pin.OUT)
semaforo1_amarillo = machine.Pin(2, machine.Pin.OUT)
semaforo1_verde = machine.Pin(4, machine.Pin.OUT)

# Semáforo 2
semaforo2_rojo = machine.Pin(22, machine.Pin.OUT)
semaforo2_amarillo = machine.Pin(21, machine.Pin.OUT)
semaforo2_verde = machine.Pin(18, machine.Pin.OUT)

# Semáforo 3
semaforo3_rojo = machine.Pin(5, machine.Pin.OUT)
semaforo3_amarillo = machine.Pin(13, machine.Pin.OUT)
semaforo3_verde = machine.Pin(12, machine.Pin.OUT)

# Semáforo 4
semaforo4_rojo = machine.Pin(16, machine.Pin.OUT)
semaforo4_amarillo = machine.Pin(17, machine.Pin.OUT)
semaforo4_verde = machine.Pin(25, machine.Pin.OUT)

# Semáforo peatonal 1
peatonal1_rojo = machine.Pin(19, machine.Pin.OUT)
peatonal1_verde = machine.Pin(23, machine.Pin.OUT)

# Semáforo peatonal 2
peatonal2_rojo = machine.Pin(14, machine.Pin.OUT)
peatonal2_verde = machine.Pin(27, machine.Pin.OUT)

# Configuración del potenciómetro
potenciómetro = machine.ADC(machine.Pin(34))
potenciómetro.atten(machine.ADC.ATTN_11DB)

# Configuración del buzzer, LED de pulso cardíaco, botón y sensor táctil
buzzer = machine.PWM(machine.Pin(26))
buzzer.duty_u16(0)  # Asegurar que el buzzer esté apagado al inicio
heartbeat_led = machine.Pin(32, machine.Pin.OUT)
button = machine.Pin(15, machine.Pin.IN, machine.Pin.PULL_UP)
touch_sensor = machine.TouchPad(machine.Pin(33))

# Variables
modo = 0  # 0: Ciclo de semáforo, 1: Pulso cardíaco
button_state = 1  # Estado inicial del botón (alto)
touch_threshold = 500  # Umbral inicial del sensor táctil (ajustado para mayor sensibilidad)
tiempo_amarillo = 3  # 3 segundos para amarillo
tiempo_todo_rojo = 2  # 2 segundos para todo rojo
tiempo_extra = 5  # 5 segundos adicionales (corregido)
usar_potenciometro = True  # True: usa potenciómetro, False: usa tiempo fijo
tiempo_verde_fijo = 30  # Tiempo verde fijo si no usas potenciómetro

# Función para leer el tiempo verde
def leer_tiempo_verde():
    if usar_potenciometro:
        valor_adc = potenciómetro.read()
        tiempo = 10 + (valor_adc * 50) // 4095
        print(f"Valor ADC: {valor_adc}, Tiempo verde: {tiempo} segundos")
        return max(10, min(60, tiempo))
    else:
        return tiempo_verde_fijo

# Función para apagar todos los LEDs
def apagar_todo():
    semaforo1_rojo.value(0)
    semaforo1_amarillo.value(0)
    semaforo1_verde.value(0)
    semaforo2_rojo.value(0)
    semaforo2_amarillo.value(0)
    semaforo2_verde.value(0)
    semaforo3_rojo.value(0)
    semaforo3_amarillo.value(0)
    semaforo3_verde.value(0)
    semaforo4_rojo.value(0)
    semaforo4_amarillo.value(0)
    semaforo4_verde.value(0)
    peatonal1_rojo.value(0)
    peatonal1_verde.value(0)
    peatonal2_rojo.value(0)
    peatonal2_verde.value(0)
    heartbeat_led.value(0)
    buzzer.duty_u16(0)  # Asegurar que el buzzer esté apagado

# Inicializar apagando todo
apagar_todo()

# Función para calibrar el sensor táctil
def calibrar_touch_sensor():
    print("Calibrando sensor táctil...")
    valores = []
    for _ in range(10):
        valores.append(touch_sensor.read())
        sleep(0.1)
    promedio = sum(valores) // len(valores)
    nuevo_umbral = promedio - 100  # Ajustar umbral 100 unidades por debajo del promedio
    print(f"Promedio sensor táctil: {promedio}, Nuevo umbral: {nuevo_umbral}")
    return max(200, nuevo_umbral)  # Umbral mínimo de 200

# Calibrar sensor táctil al inicio
touch_threshold = calibrar_touch_sensor()

# Función para pulso cardíaco
def pulso_cardiaco():
    while modo == 1:
        touch_value = touch_sensor.read()
        print(f"Valor sensor táctil: {touch_value}")  # Depuración
        if touch_value < touch_threshold:
            # Sonar buzzer si se toca el sensor
            buzzer.freq(1000)
            buzzer.duty_u16(32768)
            heartbeat_led.value(1)
            sleep(0.2)
            buzzer.duty_u16(0)
            heartbeat_led.value(0)
            sleep(0.2)
            buzzer.duty_u16(32768)
            heartbeat_led.value(1)
            sleep(0.2)
            buzzer.duty_u16(0)
            heartbeat_led.value(0)
            sleep(1)
        else:
            # Solo LED sin sonido
            heartbeat_led.value(1)
            sleep(0.2)
            heartbeat_led.value(0)
            sleep(0.2)
            heartbeat_led.value(1)
            sleep(0.2)
            heartbeat_led.value(0)
            sleep(1)
        check_button()

# Función para verificar el botón
def check_button():
    global modo, button_state
    current_state = button.value()
    print(f"Estado del botón: {current_state}")  # Depuración
    if current_state == 0 and button_state == 1:
        modo = 1 - modo
        print(f"Modo cambiado a {modo}")
        if modo == 0:
            apagar_todo()  # Apagar todo al volver al modo semáforo
        sleep(0.2)  # Debouncing para evitar rebotes
    button_state = current_state

# Ciclo principal
while True:
    check_button()
    print(f"Modo actual: {modo}")  # Depuración
    if modo == 0:
        tiempo_verde = leer_tiempo_verde()
        print(f"Tiempo de verde base: {tiempo_verde} segundos, semáforos 1 y 3: {tiempo_verde + tiempo_extra} segundos")

        # Fase 1: Semáforos 1 y 2 en verde, 3 y 4 en rojo, peatonal 1 verde
        semaforo1_verde.value(1)
        semaforo2_verde.value(1)
        semaforo1_rojo.value(0)
        semaforo2_rojo.value(0)
        semaforo3_rojo.value(1)
        semaforo4_rojo.value(1)
        semaforo3_verde.value(0)
        semaforo4_verde.value(0)
        peatonal1_rojo.value(0)
        peatonal1_verde.value(1)
        peatonal2_rojo.value(1)
        peatonal2_verde.value(0)
        time.sleep(tiempo_verde)

        # Fase 1b: Semáforo 2 a amarillo
        semaforo2_verde.value(0)
        semaforo2_amarillo.value(1)
        time.sleep(tiempo_extra)

        # Fase 1c: Semáforo 1 a amarillo
        semaforo1_verde.value(0)
        semaforo1_amarillo.value(1)
        time.sleep(tiempo_amarillo)

        # Transición: Todo rojo
        semaforo1_amarillo.value(0)
        semaforo2_amarillo.value(0)
        semaforo1_rojo.value(1)
        semaforo2_rojo.value(1)
        peatonal1_verde.value(0)
        peatonal1_rojo.value(1)
        peatonal2_rojo.value(1)
        time.sleep(tiempo_todo_rojo)

        # Fase 2: Semáforos 3 y 4 en verde, 1 y 2 en rojo, peatonal 2 verde
        semaforo3_verde.value(1)
        semaforo4_verde.value(1)
        semaforo3_rojo.value(0)
        semaforo4_rojo.value(0)
        peatonal1_rojo.value(1)
        peatonal1_verde.value(0)
        peatonal2_rojo.value(0)
        peatonal2_verde.value(1)
        time.sleep(tiempo_verde)

        # Fase 2b: Semáforo 4 a amarillo
        semaforo4_verde.value(0)
        semaforo4_amarillo.value(1)
        peatonal2_verde.value(0)
        peatonal2_rojo.value(1)
        time.sleep(tiempo_extra)

        # Fase 2c: Semáforo 3 a amarillo
        semaforo3_verde.value(0)
        semaforo3_amarillo.value(1)
        time.sleep(tiempo_amarillo)

        # Transición: Todo rojo
        semaforo3_amarillo.value(0)
        semaforo4_amarillo.value(0)
        semaforo3_rojo.value(1)
        semaforo4_rojo.value(1)
        peatonal2_rojo.value(1)
        peatonal1_rojo.value(1)
        time.sleep(tiempo_todo_rojo)
    else:
        pulso_cardiaco()