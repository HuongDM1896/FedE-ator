from expetator.leverages.gpuclock import GpuClock

class CustomGpuClock(GpuClock):
    """ Custom GPU Clock Leverage using clocks.gr instead of clocks.applications.gr """
    
    def __init__(self, dummy=False, baseline=False, steps=2, zoomfrom=0, zoomto=0):
        super().__init__()
        self.dummy = dummy
        self.baseline = baseline
        self.executor = None
        self.available_frequencies = []
        self.available_frequencies_mem = []
        self.clock_mem_max = None
        self.clock_sm_min = None
        self.nsteps = steps  
        
        # Zoom enables fine granularity within a frequency window
        if zoomto != 0 and zoomfrom != zoomto:
            self.zoom = (zoomfrom, zoomto)
        else:
            self.zoom = None

    def build(self, executor):
        """ Gather the available frequencies """
        self.executor = executor
        q = "nvidia-smi -i 0 --query-supported-clocks=gr --format=csv,noheader,nounits | tr '\n' ' '"
        clk_s = self.executor.local(q)
        clk = sorted([int(f) for f in clk_s.strip().split() if f.isdigit()])
        
        if not clk:
            raise RuntimeError("Failed to retrieve supported GPU clock frequencies.")

        self.clock_sm_min = clk[0]
        self.available_frequencies = [clk[(i * (len(clk) - 1)) // (self.nsteps - 1)] for i in range(self.nsteps)]
        
        q = "nvidia-smi -i 0 --query-supported-clocks=mem --format=csv,noheader,nounits | tr '\n' ' '"
        clk_s = self.executor.local(q)
        self.available_frequencies_mem = sorted([int(f) for f in clk_s.strip().split() if f.isdigit()])
        self.clock_mem_max = self.available_frequencies_mem[-1]

        if self.zoom:
            clkz = [f for f in clk if self.zoom[0] <= f <= self.zoom[1]]
            rest = [f for f in self.available_frequencies if f < self.zoom[0] or f > self.zoom[1]]
            self.available_frequencies = sorted(clkz + rest)

        if self.dummy:
            self.available_frequencies = [self.available_frequencies[0], self.available_frequencies[-1]]

        if self.baseline:
            self.available_frequencies = [self.available_frequencies[-1]]

    def available_states(self):
        """ Returns all available frequencies """
        return self.available_frequencies

    def start(self, freq):
        """ Sets the GPU frequency """
        if freq in self.available_frequencies:
            self.executor.local(f'nvidia-smi -i 0 -ac {self.clock_mem_max},{freq}', root=True)

    def stop(self, output_file=None):
        """ Reset GPU to default frequency """
        self.executor.local('nvidia-smi -i 0 -rac', root=True)

    def get_state(self):
        """ Returns the current min and max application frequencies using clocks.gr instead of clocks.applications.gr """
        cur_min = self.clock_sm_min
        cur_max_str = self.executor.local('nvidia-smi -i 0 --query-gpu=clocks.gr --format=csv,noheader,nounits').strip()

        try:
            cur_max = int(cur_max_str)
        except ValueError:
            cur_max = 0  # Fallback in case of an error

        return cur_min, cur_max, self.clock_mem_max

    def state_to_str(self):
        """ Returns the current min and max frequencies as a string """
        cur_min, cur_max, mem_max = self.get_state()
        return f'{cur_min} {cur_max} {mem_max}'

    def get_labels(self):
        """ Returns labels for frequencies """
        return ('fmin', 'fmax', 'fmemax')

