import board
#import digitalio
from analogio import AnalogIn
#import time
import asyncio
#import neopixel
import keypad
import supervisor

import displayio
import terminalio
from adafruit_display_shapes.rect import Rect
from adafruit_display_text import label

# can try import bitmap_label below for alternative

from i2cdisplaybus import I2CDisplayBus

import adafruit_displayio_sh1107

from settings import TIME, INCREMENT

displayio.release_displays()
# oled_reset = board.D9

# Use for I2C
i2c = board.I2C()  # uses board.SCL and board.SDA
# i2c = board.STEMMA_I2C()  # For using the built-in STEMMA QT connector on a microcontroller
display_bus = I2CDisplayBus(i2c, device_address=0x3C)

# SH1107 is vertically oriented 64x128
WIDTH = 128
HEIGHT = 64
BORDER = 2

display = adafruit_displayio_sh1107.SH1107(display_bus, width=WIDTH, height=HEIGHT)

vbat_voltage = AnalogIn(board.VOLTAGE_MONITOR)

def get_voltage(pin):
    return (pin.value * 3.3) / 65536 * 2


_TICKS_PERIOD = const(1<<29)
_TICKS_MAX = const(_TICKS_PERIOD-1)
_TICKS_HALFPERIOD = const(_TICKS_PERIOD//2)

def ticks_add(ticks, delta):
    "Add a delta to a base number of ticks, performing wraparound at 2**29ms."
    return (ticks + delta) % _TICKS_PERIOD

def ticks_diff(ticks1, ticks2):
    "Compute the signed difference between two ticks values, assuming that they are within 2**28 ticks"
    diff = (ticks1 - ticks2) & _TICKS_MAX
    diff = ((diff + _TICKS_HALFPERIOD) & _TICKS_MAX) - _TICKS_HALFPERIOD
    return diff

def ticks_less(ticks1, ticks2):
    "Return true iff ticks1 is less than ticks2, assuming that they are within 2**28 ticks"
    return ticks_diff(ticks1, ticks2) < 0


keys = keypad.Keys((board.D9, board.D5, board.D6), value_when_pressed=False, pull=True)




splash = displayio.Group()
display.root_group = splash

color_bitmap = displayio.Bitmap(WIDTH, HEIGHT, 1)
color_palette = displayio.Palette(1)
color_palette[0] = 0x000000
bg_sprite = displayio.TileGrid(color_bitmap, pixel_shader=color_palette, x=0, y=0)
#print(bg_sprite.position)
splash.append(bg_sprite)

B_WIDTH = const(24)
B_HEIGHT = const(10)
B_X = const(95)
B_Y = const(5)
WHITE = const(0xFFFFFF)
BLACK = const(0x000000)


battery = Rect(x=B_X, y=B_Y, width=B_WIDTH, height=B_HEIGHT,
               fill=BLACK, outline=WHITE)
splash.append(battery)

def get_fill_level(volts):
    if volts > 3.9:
        fill_level = B_WIDTH
    elif volts > 3.7:
        fill_level = B_WIDTH*3/4
    elif volts > 3.5:
        fill_level = B_WIDTH*1/2
    elif volts > 3.3:
        fill_level = B_WIDTH*1/4
    else:
        fill_level = B_WIDTH*1/12
    return int(fill_level)



async def battery_ind():
    while True:
        battery_voltage = get_voltage(vbat_voltage)
        print(f'{battery_voltage=}')
        battery_level = Rect(x=B_X, y=B_Y, width=get_fill_level(battery_voltage),
                         height=B_HEIGHT,fill=WHITE, outline=WHITE)
        splash.append(battery_level)
        await asyncio.sleep(60)
    

        
MAIN_X = 9
MAIN_Y = 16
text1 = ""  # overly long to see where it clips
text_area = label.Label(terminalio.FONT, text=text1,scale=2, color=0xFFFFFF,
                        x=MAIN_X, y=MAIN_Y)
text_area2 = label.Label(terminalio.FONT, text=text1,scale=2, color=0xFFFFFF,
                        x=MAIN_X+40, y=MAIN_Y+30)

text_areas = [text_area2,text_area]

splash.append(text_area)
splash.append(text_area2)

async def start_loop(start_times,areas):
    print(start_times)
    for i in [0,1]:
        minutes, seconds = divmod(int(start_times[i]), 60)    
        areas[i].text = f'{minutes:02d}:{seconds:02d}'
    while True:
        event = keys.events.get()
        
        if event and event.pressed:
            
            if event.key_number in [0,1]:
                return start_times,event
        await asyncio.sleep(0.1)
            
async def game_loop(start_time,event,areas):
    time_rem = [start_time[0]*1000,start_time[1]*1000]
    tick = 0
    b_time = None
    flag = False
   
    current_key = event.key_number
    time_rem[(current_key+1)%2] += INCREMENT * 1000     

    a_time = event.timestamp
    a_time_rem = time_rem[current_key]
    running = True    
    
    while True:
        event = keys.events.get()
        
        if b_time is not None:
            delta = ticks_diff(supervisor.ticks_ms(),b_time)
            if delta > 2000:
                break
        if event and event.key_number == 2 and event.released:
            b_time = None
            
        if event and event.pressed:
            
            if event.key_number in [0,1]:
                
                incr = INCREMENT * 1000
                if current_key == event.key_number:
                    if running or flag:
                        continue
                    else:
                        incr = 0
                elif current_key is not None and time_rem[current_key]==0:
                    incr = 0
                    flag = True
                elif flag:
                    running = False
                    continue
                    
                current_key = event.key_number
                time_rem[(current_key+1)%2] += incr    

                a_time = event.timestamp
                a_time_rem = time_rem[current_key]
                running = True
                print(f'press: {a_time=} {a_time_rem=} {time_rem=}')
            elif event.key_number == 2:
                a_time = await pause_loop(time_rem,current_key,areas)
                a_time_rem = time_rem[current_key]
                           
        await asyncio.sleep(0.1)         
        if running:
            delta = ticks_diff(supervisor.ticks_ms(),a_time)
            time_rem[current_key] = a_time_rem - delta
            if time_rem[current_key] <= 0:
                time_rem[current_key] = 0
                return time_rem, current_key, areas
            #print(f'{a_time=} {a_time_rem=} {time_rem=}')

        for i in [0,1]:
            suffix = ''
            if time_rem[i] == 0:
                suffix = 'F'

            minutes, seconds = divmod(int(time_rem[i]/1000), 60)    
            areas[i].text = f'{minutes:02d}:{seconds:02d}{suffix}'
        

async def pause_loop(start_times,current_key,areas):
    
    minutes, seconds = divmod(int(start_times[current_key]/1000), 60)    
    areas[current_key].text = f'{minutes:02d}:{seconds:02d}*'
    while True:
        event = keys.events.get()
        if event and event.pressed and event.key_number == 2:
            return event.timestamp
        await asyncio.sleep(0.1)
            
async def flag_loop(start_times,current_key,areas):
    time_rem = [start_times[0],start_times[1]]
    minutes, seconds = (0,0)    
    areas[current_key].text = f'{minutes:02d}:{seconds:02d}F'
    running = False
    game_over = False
    flagged_key = (current_key+1)%2
    #a_time_rem = time_rem[current_key]
    while not game_over:
        event = keys.events.get()
        if event and event.pressed:
            
            if event.key_number == flagged_key:
                if running:
                    continue
                else:
                    current_key = event.key_number
                    press_time = event.timestamp
                    a_time_rem = time_rem[current_key]
                    running = True
            else:
                running = False
                game_over = True
                
        #    return event.timestamp
        await asyncio.sleep(0.1)
        if running:
            delta = ticks_diff(supervisor.ticks_ms(),press_time)
            time_rem[current_key] = a_time_rem - delta
            suffix = ''
            if time_rem[current_key] <= 0:
                time_rem[current_key] = 0
                suffix = 'f'
            minutes, seconds = divmod(int(time_rem[current_key]/1000), 60)    
            areas[current_key].text = f'{minutes:02d}:{seconds:02d}{suffix}'
            
    while True:
        await asyncio.sleep(0.1)

async def timer(start_time,areas):
    time_rem = [start_time*1000,start_time*1000]
    tick = 0
    running  = False
    b_time = None
    current_key = None
    flag = False
    while True:
        event = keys.events.get()
        
        if b_time is not None:
            delta = ticks_diff(supervisor.ticks_ms(),b_time)
            if delta > 2000:
                break
        if event and event.key_number == 2 and event.released:
            b_time = None
            
        if event and event.pressed:
            
            if event.key_number in [0,1]:
                
                incr = INCREMENT * 1000
                if current_key == event.key_number:
                    if running or flag:
                        continue
                    else:
                        incr = 0
                elif current_key is not None and time_rem[current_key]==0:
                    incr = 0
                    flag = True
                elif flag:
                    running = False
                    continue
                    
                current_key = event.key_number
                time_rem[(current_key+1)%2] += incr    

                a_time = event.timestamp
                a_time_rem = time_rem[current_key]
                running = True
                print(f'press: {a_time=} {a_time_rem=} {time_rem=}')
            elif event.key_number == 2:
                b_time = event.timestamp
                if running:
                    running = False
                elif current_key is not None and not flag:
                    a_time = b_time
                    a_time_rem = time_rem[current_key]
                    running = True                    
                
        await asyncio.sleep(0.1)         
        if running:
            delta = ticks_diff(supervisor.ticks_ms(),a_time)
            time_rem[current_key] = a_time_rem - delta
            if time_rem[current_key] <= 0:
                time_rem[current_key] = 0
            #print(f'{a_time=} {a_time_rem=} {time_rem=}')

        for i in [0,1]:
            suffix = ''
            if current_key is not None and not running:   
                if i == current_key and not flag:
                    suffix = '*'
            if time_rem[i] == 0:
                suffix = 'F'

            minutes, seconds = divmod(int(time_rem[i]/1000), 60)    
            areas[i].text = f'{minutes:02d}:{seconds:02d}{suffix}'            
        



async def main():  # Don't forget the async!
    b_task = asyncio.create_task(battery_ind())
    while True:
        #start_task = asyncio.create_task(start_loop(TIME,text_areas))
        #show_task = asyncio.create_task(timer(TIME,text_areas))
        start_times, event = await start_loop(TIME, text_areas)
        
        print(start_times, event.key_number, event.timestamp)
        start_time, current_key, areas = await game_loop(start_times,event,text_areas)
        await flag_loop(start_time, current_key, areas)
        #await show_task
        print("restart")

asyncio.run(main())





