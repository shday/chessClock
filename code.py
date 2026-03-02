import json
import board
import asyncio
import keypad
import supervisor
import displayio
import terminalio
from analogio import AnalogIn
from adafruit_display_shapes.rect import Rect
from adafruit_display_text import label

# can try import bitmap_label below for alternative

from i2cdisplaybus import I2CDisplayBus

#import adafruit_displayio_sh1107
import adafruit_displayio_ssd1306

displayio.release_displays()
# oled_reset = board.D9

# Use for I2C
i2c = board.I2C()  # uses board.SCL and board.SDA
display_bus = I2CDisplayBus(i2c, device_address=0x3C)

# SH1107 is vertically oriented 64x128
WIDTH = 128
HEIGHT = 64
BORDER = 2

#display = adafruit_displayio_sh1107.SH1107(display_bus, width=WIDTH, height=HEIGHT)
display = adafruit_displayio_ssd1306.SSD1306(display_bus, width=WIDTH, height=HEIGHT,
                                             rotation=0)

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


keys = keypad.Keys((board.D5, board.D9, board.D6), value_when_pressed=False, pull=True)


splash = displayio.Group()
display.root_group = splash


B_WIDTH = const(16)
B_HEIGHT = const(6)
#B_X = const(100)
#B_Y = const(5)
WHITE = const(0xFFFFFF)
BLACK = const(0x000000)


battery = Rect(x=WIDTH - B_WIDTH, y=0, width=B_WIDTH, height=B_HEIGHT,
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
    battery_level = Rect(x=WIDTH - B_WIDTH, y=0, width=2,
                         height=B_HEIGHT,fill=WHITE, outline=WHITE)
    splash.append(battery_level)
    while True:
        battery_voltage = get_voltage(vbat_voltage)
        print(f'{battery_voltage=}')
        splash.remove(battery_level)
        battery_level = Rect(x=WIDTH - B_WIDTH, y=0, width=get_fill_level(battery_voltage),
                         height=B_HEIGHT,fill=WHITE, outline=WHITE)
        splash.append(battery_level)

        await asyncio.sleep(60)
    

        
MAIN_X = 2
MAIN_Y = 16

text_area = label.Label(terminalio.FONT, text='',scale=2, color=0xFFFFFF,
                        line_spacing = 1,
                        anchor_point = (0,0),anchored_position=(0,MAIN_Y))
                        #x=MAIN_X, y=MAIN_Y)
text_area2 = label.Label(terminalio.FONT, text='',scale=2, color=0xFFFFFF,
                        line_spacing = 1,
                        anchor_point = (1,0),anchored_position=(WIDTH,MAIN_Y))
                        #x=MAIN_X+50, y=MAIN_Y+30)

text_area3 = label.Label(terminalio.FONT, text='',scale=1, color=0xFFFFFF,
                        x=MAIN_X, y=MAIN_Y+40)

splash.append(text_area)
splash.append(text_area2)
splash.append(text_area3)


class GameTimer:
    def __init__(self,settings):
        print(settings)
        self.time_rem  = [settings['times'][0]*1000,
                          settings['times'][1]*1000] #ms
        self.text_areas = [text_area,text_area2,text_area3]
        self.incr = settings['increment'] * 1000

    def show(self,side,suffix=''):
        if side == 2:
            self.text_areas[2].text = f'incr:{self.incr//1000}'
        else:    
            minutes, seconds = divmod(int(self.time_rem[side]/1000), 60)    
            new_text = f'{minutes:02d}:{seconds:02d}{suffix}'
            if new_text != self.text_areas[side].text:
                self.text_areas[side].text = f'{minutes:0d}:{seconds:02d}{suffix}'


    def increase(self,side):

        time = self.time_rem[side]//1000
        if time < 12:
            time += 1
        elif time < 30:
            time = (time + 5)//5*5          
        elif time < 120:
            time = (time + 30)//30*30 
        else:
            time = (time + 60)//60*60
        self.time_rem[side] = time*1000
        self.show(side)

    def decrease(self,side):
        time = self.time_rem[side]//1000
        if time <= 12:
            time -= 1
        elif time <= 30:
            time = (time - 5)//5*5          
        elif time <= 120:
            time = (time - 30)//30*30 
        else:
            time = (time - 60)//60*60
        self.time_rem[side] = time*1000
        self.show(side)

    async def flash(self,side,stop_flag):
        while not stop_flag.is_set():
            area = self.text_areas[side]

            area.color = BLACK # On
            await asyncio.sleep(0.25)
            
            area.color = WHITE  # Off
            await asyncio.sleep(0.5)


def clock_side(key):
    return (key+1)%2
        

async def start_loop(timer):
    print(timer.time_rem)
    timer.show(0)
    timer.show(1)

    while True:
        event = keys.events.get()
        
        if event and event.pressed:
            return timer,event

        await asyncio.sleep(0.1)

async def settings_loop(timer):
    timer.show(2)
    for i in [0,1,2]:
        stop_flag = asyncio.Event()
        flash_task = asyncio.create_task(timer.flash(i,stop_flag))
        while True:
            event = keys.events.get()
            if event and event.pressed:
                if event.key_number == 2:
                    stop_flag.set()
                    await flash_task
                    break
                elif event.key_number == 0:
                    if i == 2:
                        timer.incr -= 1000
                        timer.show(2)
                    else:
                        timer.decrease(i)
                        
                elif event.key_number == 1:
                    if i == 2:
                        timer.incr += 1000
                        timer.show(2)
                    else:
                        timer.increase(i)

            await asyncio.sleep(0.1)
    settings = {"times": [timer.time_rem[0]//1000,timer.time_rem[1]//1000],
                "increment": timer.incr//1000}
    try:
        with open('settings.json','w') as f:
            json.dump(settings,f)
    except OSError:
        print('Could not write settings')
    timer.text_areas[2].text = ''
    return settings

async def game_loop(timer,event):
    current_key = event.key_number
    a_time = event.timestamp
    a_time_rem = timer.time_rem[clock_side(current_key)]   
    print(f'{current_key=} {a_time=} {a_time_rem=} {timer.time_rem=}')
    press_time = None
    while True:
        event = keys.events.get()
        if press_time is not None:
            delta = ticks_diff(supervisor.ticks_ms(),press_time)
            if delta > 2000:
                return timer, 2    
        if event and event.pressed:
            
            if event.key_number in [0,1]:
                
                if current_key == event.key_number:
                    continue
                    
                current_key = event.key_number   
                timer.time_rem[current_key] += timer.incr
                timer.show(current_key)

                a_time = event.timestamp
                a_time_rem = timer.time_rem[clock_side(current_key)]
                print(f'{current_key=} {a_time=} {len(keys.events)=} {timer.time_rem=}')
            elif event.key_number == 2:
                press_time = event.timestamp

        elif event and event.released and event.key_number == 2:
                press_time = None
                a_time = await pause_loop(timer,current_key)
                if a_time is not None:
                    a_time_rem = timer.time_rem[clock_side(current_key)]  
                else:
                    return timer, 2         

        await asyncio.sleep(0.01)         

        delta = ticks_diff(supervisor.ticks_ms(),a_time)
        timer.time_rem[clock_side(current_key)] = a_time_rem - delta
        if timer.time_rem[clock_side(current_key)] <= 0:
            timer.time_rem[clock_side(current_key)] = 0
            return timer, current_key

        timer.show(clock_side(current_key))
        

async def pause_loop(timer,current_key):
    timer.show(clock_side(current_key),suffix='\npause')
    press_time = None
    while True:
        event = keys.events.get()
        if press_time is not None:
            delta = ticks_diff(supervisor.ticks_ms(),press_time)
            if delta > 2000:
                return None  
        if event and event.released and event.key_number == 2:
            return event.timestamp
        elif event and event.pressed and event.key_number == 2:
            press_time = event.timestamp
        await asyncio.sleep(0.1)
            
async def flag_loop(timer,current_key):
    if current_key == 2:
        return
    timer.show(clock_side(current_key),suffix='\n Flag')  
    running = False
    game_over = False
    flagged_key = (current_key+1)%2

    while not game_over:
        event = keys.events.get()
        if event and event.pressed:
            
            if event.key_number == flagged_key:
                if running:
                    continue
                else:
                    current_key = event.key_number
                    press_time = event.timestamp
                    a_time_rem = timer.time_rem[clock_side(current_key)]
                    running = True
            else:
                running = False
                game_over = True
                if event.key_number == 2:
                    press_time = event.timestamp
                else:
                    press_time = None
                
        await asyncio.sleep(0.1)
        if running:
            delta = ticks_diff(supervisor.ticks_ms(),press_time)
            timer.time_rem[clock_side(current_key)] = a_time_rem - delta
            suffix = ''
            if timer.time_rem[clock_side(current_key)] <= 0:
                timer.time_rem[clock_side(current_key)] = 0
                suffix = '\n flag'
            timer.show(clock_side(current_key),suffix)
            
    while True:
        event = keys.events.get()

        if press_time is not None:
            delta = ticks_diff(supervisor.ticks_ms(),press_time)
            if delta > 2000:
                break
        
        if event and event.key_number == 2:
            if event.released:
                press_time = None
            elif event.pressed:
                press_time = event.timestamp
        await asyncio.sleep(0.1)

def parse_settings():
    with open('settings.json') as f:
        d = json.load(f)
    print(f'{d=}')
    return d

async def main():  # Don't forget the async!
    b_task = asyncio.create_task(battery_ind())
    settings = parse_settings()
    while True:
        timer = GameTimer(settings)
        new_timer, event = await start_loop(timer)
        print(new_timer.time_rem, event.key_number, event.timestamp)
        if event.key_number in [0,1]:
            new_timer, current_key = await game_loop(new_timer,event)
            await flag_loop(new_timer, current_key)
        elif event.key_number == 2:
            settings = await settings_loop(new_timer)

        print("restart")

asyncio.run(main())





