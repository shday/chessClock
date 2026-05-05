class GameTimer:
    """
    A class to manage the timing of chess games by tracking player times and handling time controls.
    
    Attributes:
        white_time (int): The remaining time for the white player in seconds.
        black_time (int): The remaining time for the black player in seconds.
        time_control (int): The total time allocated for each player in seconds.
        is_running (bool): A flag indicating whether the timer is currently running.
    
    Methods:
        start_timer(): Starts the timer for the current player.
        stop_timer(): Stops the timer, preserving the current time.
        reset_timer(): Resets both players' times to the initial time control value.
    
    Usage:
        timer = GameTimer(time_control=300)  # 5 minutes per player
        timer.start_timer()  # Start timing for the white player
        timer.stop_timer()  # Pause the timer
        timer.reset_timer()  # Reset to time control
    """

    def __init__(self, time_control):
        self.white_time = time_control
        self.black_time = time_control
        self.time_control = time_control
        self.is_running = False

    def start_timer(self):
        """
        Starts the timer for the current player. Adjusts the time accordingly when switching players.
        """
        # Code to start the timer...

    def stop_timer(self):
        """
        Stops the timer, preserving the current time for the player whose turn it is.
        """
        # Code to stop the timer...

    def reset_timer(self):
        """
        Resets both players' times to the initial time control value and stops the timer.
        """
        self.white_time = self.time_control
        self.black_time = self.time_control
        self.is_running = False
        # Additional code if needed to reflect the reset in the game state
