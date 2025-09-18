import machine
from machine import mem32, Pin, TouchPad, ADC
import time

# Registro GPIO_OUT
GPIO_OUT_REG = 0x3FF44004

# Pines
boton_peatonal = Pin(21, Pin.IN, Pin.PULL_UP)
boton_cardiaco = Pin(32, Pin.IN, Pin.PULL_UP)
touch = TouchPad(Pin(33))
buzzer = Pin(15, Pin.OUT)
potenciometro = ADC(Pin(34))
potenciometro.atten(ADC.ATTN_11DB)

# Estado global
modo_actual = "semaforo"  # puede ser "semaforo" o "cardiaco"
solicitud_peatonal = False

# Pines de semáforo como salida
for p in [0,2,4,5,12,13,14,16,17,18,19,22,23,25,27]:
    Pin(p, Pin.OUT)

# -----------------------------
# Funciones auxiliares
# -----------------------------
def leer_tiempo_potenciometro():
    # Lee el valor del potenciómetro (0-4095) y lo mapea a un tiempo entre 10 y 60 segundos
    valor_adc = potenciometro.read()
    tiempo = 10 + (valor_adc / 4095) * (60 - 10)  # Mapeo lineal
    print(f"Potenciómetro: ADC={valor_adc}, Tiempo={tiempo:.2f} segundos")  # Nuevo: Imprime lectura del potenciómetro
    return tiempo

def esperar(segundos):
    global solicitud_peatonal, modo_actual
    inicio = time.time()
    while time.time() - inicio < segundos:
        if boton_peatonal.value() == 0:
            solicitud_peatonal = True
        # Cambiar modo cardiaco con botón 32
        if boton_cardiaco.value() == 0:
            modo_actual = "cardiaco" if modo_actual == "semaforo" else "semaforo"
            print("🔄 Cambio de modo:", modo_actual)
            time.sleep(0.3)  # debounce
        # Controlar buzzer por touch solo en modo cardiaco
        if modo_actual == "cardiaco" and touch.read() < 400:
            buzzer.on()
        else:
            buzzer.off()
        time.sleep(0.05)

def modo_peatonal():
    global solicitud_peatonal
    print("🚶 Botón peatonal presionado")
    esperar(5)
    # Lógica semáforo peatones
    valor = (1<<0) | (1<<22) | (1<<5) | (1<<16) | (1<<23) | (1<<27)
    mem32[GPIO_OUT_REG] = valor
    esperar(7)
    for _ in range(3):
        mem32[GPIO_OUT_REG] = valor & ~((1<<23)|(1<<27))
        time.sleep(0.5)
        mem32[GPIO_OUT_REG] = valor
        time.sleep(0.5)
    valor_fin = (1<<0) | (1<<22) | (1<<5) | (1<<16) | (1<<19) | (1<<14)
    mem32[GPIO_OUT_REG] = valor_fin
    time.sleep(2)
    print("✅ Fin cruce peatonal")
    solicitud_peatonal = False

def titilar_amarillo(valor, bit_amarillo):
    for _ in range(3):
        mem32[GPIO_OUT_REG] = valor & ~(1<<bit_amarillo)
        time.sleep(0.5)
        mem32[GPIO_OUT_REG] = valor
        time.sleep(0.5)

# -----------------------------
# Ciclo principal semáforo
# -----------------------------
while True:
    if modo_actual == "semaforo":
        # =====================
        # FASE 1: Carrera 77
        # =====================
        valor = (1<<4) | (1<<18) | (1<<27) | (1<<5) | (1<<16) | (1<<19)
        mem32[GPIO_OUT_REG] = valor
        esperar(leer_tiempo_potenciometro())

        for _ in range(5):
            mem32[GPIO_OUT_REG] = valor & ~(1<<27)
            esperar(0.5)
            mem32[GPIO_OUT_REG] = valor
            esperar(0.5)

        valor = (valor & ~(1<<4)) | (1<<2)
        titilar_amarillo(valor, 2)
        esperar(3)

        valor = (valor & ~(1<<2)) | (1<<0)
        mem32[GPIO_OUT_REG] = valor
        esperar(3)

        valor = (valor & ~(1<<18)) | (1<<21)
        titilar_amarillo(valor, 21)
        esperar(3)

        valor = (valor & ~(1<<21)) | (1<<22)
        mem32[GPIO_OUT_REG] = valor
        esperar(1)

        if solicitud_peatonal:
            modo_peatonal()

        # =====================
        # FASE 2: Calle 65
        # =====================
        valor = (1<<12) | (1<<25) | (1<<23) | (1<<0) | (1<<22) | (1<<14)
        mem32[GPIO_OUT_REG] = valor
        esperar(leer_tiempo_potenciometro())

        for _ in range(5):
            mem32[GPIO_OUT_REG] = valor & ~(1<<23)
            esperar(0.5)
            mem32[GPIO_OUT_REG] = valor
            esperar(0.5)

        valor = (valor & ~(1<<12)) | (1<<13)
        titilar_amarillo(valor, 13)
        esperar(3)

        valor = (valor & ~(1<<13)) | (1<<5)
        mem32[GPIO_OUT_REG] = valor
        esperar(3)

        valor = (valor & ~(1<<25)) | (1<<17)
        titilar_amarillo(valor, 17)
        esperar(3)

        valor = (valor & ~(1<<17)) | (1<<16)
        mem32[GPIO_OUT_REG] = valor
        esperar(1)

        if solicitud_peatonal:
            modo_peatonal()

    else:
        # Modo cardiaco activo, esperar hasta volver al semáforo
        print("❤️ Modo cardiaco activo, toca el botón 32 para salir")
        while modo_actual == "cardiaco":
            if touch.read() < 400:
                buzzer.on()
            else:
                buzzer.off()
            if boton_cardiaco.value() == 0:
                modo_actual = "semaforo"
                buzzer.off()
                print("🔄 Regreso a semáforo")
                time.sleep(0.3)
            time.sleep(0.05)
