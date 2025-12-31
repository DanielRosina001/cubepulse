// Timer state
let timerState = 'idle'; // idle, ready, holding, running, stopped
let startTime = 0;
let endTime = 0;
let timerInterval = null;
let currentScramble = '';
let holdTimeout = null;

// DOM elements
const timerDisplay = document.getElementById('timer');
const scrambleDisplay = document.getElementById('scramble');
const timerStateDisplay = document.getElementById('timer-state');
const penaltyButtons = document.getElementById('penalty-buttons');
const newScrambleBtn = document.getElementById('new-scramble-btn');

// Initialization
document.addEventListener('DOMContentLoaded', () => {
    loadNewScramble();
});

// Scramble generation
async function loadNewScramble() {
    try {
        const response = await fetch('/scramble');
        const data = await response.json();
        currentScramble = data.scramble;
        scrambleDisplay.textContent = currentScramble;
        resetTimer();
    } catch (error) {
        console.error('Error loading scramble:', error);
        scrambleDisplay.textContent = 'Error loading scramble';
    }
}

newScrambleBtn.addEventListener('click', loadNewScramble);

// Timer functions
function formatTime(milliseconds) {
    const seconds = (milliseconds / 1000).toFixed(2);
    return seconds;
}

function updateTimerDisplay() {
    const elapsed = Date.now() - startTime;
    timerDisplay.textContent = formatTime(elapsed);
}

function resetTimer() {
    timerState = 'idle';
    timerDisplay.textContent = '0.00';
    timerDisplay.className = 'timer-display text-center my-4';
    timerStateDisplay.textContent = 'Ready';
    penaltyButtons.classList.remove('d-flex');
    penaltyButtons.style.display = 'none';
    if (timerInterval) {
        clearInterval(timerInterval);
        timerInterval = null;
    }
    if (holdTimeout) {
        clearTimeout(holdTimeout);
        holdTimeout = null;
    }
}

function startTimer() {
    timerState = 'running';
    startTime = Date.now();
    timerDisplay.className = 'timer-display text-center my-4 running';
    timerStateDisplay.textContent = 'Solving...';

    timerInterval = setInterval(updateTimerDisplay, 10);
}

function stopTimer() {
    timerState = 'stopped';
    endTime = Date.now();

    clearInterval(timerInterval);
    timerInterval = null;

    const finalTime = (endTime - startTime) / 1000;
    timerDisplay.textContent = formatTime(endTime - startTime);
    timerDisplay.className = 'timer-display text-center my-4';
    timerStateDisplay.textContent = 'Select result';

    penaltyButtons.classList.add('d-flex');
    penaltyButtons.style.display = '';
}

let spacePressed = false;

// Unified function to handle timer start (from keyboard or touch)
function handleTimerPress() {
    if (timerState === 'running') {
        // Stop timer
        stopTimer();
        spacePressed = false;
    } else if (timerState === 'idle' && !spacePressed) {
        // Start holding
        spacePressed = true;
        timerState = 'holding';
        timerDisplay.className = 'timer-display text-center my-4 holding';
        timerStateDisplay.textContent = 'Hold...';

        // Become ready
        holdTimeout = setTimeout(() => {
            if (timerState === 'holding') {
                timerState = 'ready';
                timerDisplay.className = 'timer-display text-center my-4 ready';
                timerStateDisplay.textContent = 'Release to start!';
            }
        }, 500);
    }
}

// Unified timer release
function handleTimerRelease() {
    spacePressed = false;

    if (timerState === 'holding') {
        // Reset
        clearTimeout(holdTimeout);
        resetTimer();
    } else if (timerState === 'ready') {
        // Start timer
        clearTimeout(holdTimeout);
        startTimer();
    }
}

// Keyboard event listeners
document.addEventListener('keydown', (e) => {
    // Ignore if typing in input field
    if (e.target.tagName === 'INPUT' || e.target.tagName === 'TEXTAREA') {
        return;
    }

    if (e.code === 'Space') {
        e.preventDefault();
        handleTimerPress();
    }
});

document.addEventListener('keyup', (e) => {
    // Ignore if typing in input field
    if (e.target.tagName === 'INPUT' || e.target.tagName === 'TEXTAREA') {
        return;
    }

    if (e.code === 'Space') {
        e.preventDefault();
        handleTimerRelease();
    }
});

// Touch event listeners for mobile support
timerDisplay.addEventListener('touchstart', (e) => {
    e.preventDefault();
    handleTimerPress();
});

timerDisplay.addEventListener('touchend', (e) => {
    e.preventDefault();
    handleTimerRelease();
});

// Penalty button handlers
document.getElementById('ok-btn').addEventListener('click', () => {
    saveSolve(false, false);
});

document.getElementById('plus-two-btn').addEventListener('click', () => {
    saveSolve(false, true);
});

document.getElementById('dnf-btn').addEventListener('click', () => {
    saveSolve(true, false);
});

// Save solve
async function saveSolve(dnf, plusTwo) {
    const time = (endTime - startTime) / 1000;

    try {
        const response = await fetch('/save_solve', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                scramble: currentScramble,
                time: time,
                dnf: dnf,
                plus_two: plusTwo
            })
        });

        if (response.ok) {
            // Reload page to update stats
            window.location.reload();
        } else {
            console.error('Error saving solve');
            alert('Error saving solve. Please try again.');
            resetTimer();
        }
    } catch (error) {
        console.error('Error saving solve:', error);
        alert('Error saving solve. Please try again.');
        resetTimer();
    }
}

// Delete solve
async function deleteSolve(solveId) {
    if (!confirm('Are you sure you want to delete this solve?')) {
        return;
    }

    try {
        const response = await fetch(`/delete_solve/${solveId}`, {
            method: 'POST'
        });

        if (response.ok) {
            window.location.reload();
        } else {
            alert('Error deleting solve. Please try again.');
        }
    } catch (error) {
        console.error('Error deleting solve:', error);
        alert('Error deleting solve. Please try again.');
    }
}
