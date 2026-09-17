# Play and develop Kaiju Guardians

## Players

1. Install Python 3.10 or newer.
2. In the project folder, create and activate a virtual environment:

   ```sh
   python3 -m venv .venv
   source .venv/bin/activate
   ```

   On Windows, use `.venv\Scripts\activate`.

3. Install and launch the game:

   ```sh
   pip install -e .
   python -m kaiju_guardians
   ```

4. Create a profile, choose the active guardians, complete the required
   Training Nexus, and begin the Temple of Titans.

Use `C` on the opening screen to open the campaign map. During a mission, use
`M` for the map, `T` for training, and Escape to quit. Progress saves when the
victory screen offers **Save Progress**; select the same profile and **Continue
Save** on a later launch.

## Developers

1. Clone the repository and enter it:

   ```sh
   git clone https://github.com/kaiju-guardians/earth-protectors.git
   cd earth-protectors
   ```

2. Create a virtual environment, then install development dependencies:

   ```sh
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -e ".[dev]"
   ```

3. Launch the playable with a chosen window size:

   ```sh
   python -m kaiju_guardians --resolution 1280x720
   ```

4. Enable developer level selection when testing a particular campaign zone:

   ```sh
   KAIJU_GUARDIANS_DEV_MODE=1 python -m kaiju_guardians
   ```

   The profile screen then exposes the local developer profile and level picker.

5. Run the focused gameplay checks before submitting a change:

   ```sh
   PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python3 -m pytest tests/unit/p0/gameplay -q -o addopts=''
   ```

The default entry point is `src/kaiju_guardians/main.py`, which launches the
current Pygame playable. `--legacy --windowed` runs the older framework for
maintenance work.
