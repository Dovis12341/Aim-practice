const canvas = document.getElementById('tetris-canvas');
const context = canvas.getContext('2d');
const nextCanvas = document.getElementById('next-canvas');
const nextContext = nextCanvas.getContext('2d');

const ROWS = 20;
const COLS = 10;
const BLOCK_SIZE = 24;

// NES Color Palettes (Primary, Secondary)
const PALETTES = [
    { primary: '#3c58ff', secondary: '#ffffff' }, // Level 0
    { primary: '#009600', secondary: '#ffffff' }, // Level 1
    { primary: '#ff00ff', secondary: '#ffffff' }, // Level 2
    { primary: '#3c58ff', secondary: '#009600' }, // Level 3
    { primary: '#ff0080', secondary: '#32fb4c' }, // Level 4
    { primary: '#32fb4c', secondary: '#3c58ff' }, // Level 5
    { primary: '#ff0000', secondary: '#3c58ff' }, // Level 6
    { primary: '#8000ff', secondary: '#ff0000' }, // Level 7
    { primary: '#3c58ff', secondary: '#ff0000' }, // Level 8
    { primary: '#3c58ff', secondary: '#ffa500' }  // Level 9
];

const TETROMINOES = {
    'T': [[ [0, 1, 0], [1, 1, 1], [0, 0, 0] ], [ [0, 1, 0], [0, 1, 1], [0, 1, 0] ], [ [0, 0, 0], [1, 1, 1], [0, 1, 0] ], [ [0, 1, 0], [1, 1, 0], [0, 1, 0] ]],
    'J': [[ [1, 0, 0], [1, 1, 1], [0, 0, 0] ], [ [0, 1, 1], [0, 1, 0], [0, 1, 0] ], [ [0, 0, 0], [1, 1, 1], [0, 0, 1] ], [ [0, 1, 0], [0, 1, 0], [1, 1, 0] ]],
    'Z': [[ [1, 1, 0], [0, 1, 1], [0, 0, 0] ], [ [0, 0, 1], [0, 1, 1], [0, 1, 0] ]],
    'O': [[ [1, 1], [1, 1] ]],
    'S': [[ [0, 1, 1], [1, 1, 0], [0, 0, 0] ], [ [0, 1, 0], [0, 1, 1], [0, 0, 1] ]],
    'L': [[ [0, 0, 1], [1, 1, 1], [0, 0, 0] ], [ [0, 1, 0], [0, 1, 0], [0, 1, 1] ], [ [0, 0, 0], [1, 1, 1], [1, 0, 0] ], [ [1, 1, 0], [0, 1, 0], [0, 1, 0] ]],
    'I': [[ [0, 0, 0, 0], [1, 1, 1, 1], [0, 0, 0, 0], [0, 0, 0, 0] ], [ [0, 0, 1, 0], [0, 0, 1, 0], [0, 0, 1, 0], [0, 0, 1, 0] ]]
};

function createGrid() {
    return Array.from({ length: ROWS }, () => Array(COLS).fill(0));
}

let grid = createGrid();
let score = 0;
let lines = 0;
let level = 0;
let pieceStats = { 'T': 0, 'J': 0, 'Z': 0, 'O': 0, 'S': 0, 'L': 0, 'I': 0 };
let lastPiece = null;
let isGameOver = false;

let player = {
    pos: { x: 0, y: 0 },
    type: null,
    rotation: 0,
    next: null
};

// NES Randomizer logic
function getRandomPiece() {
    const pieces = 'TJZOSLI';
    let piece = pieces[Math.floor(Math.random() * 7)];
    // Try to reroll once if it's a repeat
    if (piece === lastPiece) {
        piece = pieces[Math.floor(Math.random() * 7)];
    }
    return piece;
}

function resetPlayer() {
    if (player.next === null) {
        player.type = getRandomPiece();
        while ('SZ'.includes(player.type)) { // Original NES avoids S, Z, or O (some versions) on first piece
            player.type = getRandomPiece();
        }
        player.next = getRandomPiece();
    } else {
        player.type = player.next;
        player.next = getRandomPiece();
    }

    lastPiece = player.type;
    pieceStats[player.type]++;
    updateStats();

    player.rotation = 0;
    player.pos.y = 0;
    player.pos.x = Math.floor(COLS / 2) - Math.floor(TETROMINOES[player.type][0][0].length / 2);

    if (collide(grid, player)) {
        isGameOver = true;
    }
}

function collide(grid, player) {
    const matrix = TETROMINOES[player.type][player.rotation];
    for (let y = 0; y < matrix.length; ++y) {
        for (let x = 0; x < matrix[y].length; ++x) {
            if (matrix[y][x] !== 0) {
                if (!grid[y + player.pos.y] || grid[y + player.pos.y][x + player.pos.x] !== 0) {
                    return true;
                }
            }
        }
    }
    return false;
}

function merge(grid, player) {
    const matrix = TETROMINOES[player.type][player.rotation];
    matrix.forEach((row, y) => {
        row.forEach((value, x) => {
            if (value !== 0) {
                if (grid[y + player.pos.y]) {
                    grid[y + player.pos.y][x + player.pos.x] = player.type;
                }
            }
        });
    });
}

function playerMove(dir) {
    player.pos.x += dir;
    if (collide(grid, player)) {
        player.pos.x -= dir;
        return false;
    }
    return true;
}

function playerRotate(dir) {
    const states = TETROMINOES[player.type].length;
    const oldRotation = player.rotation;
    player.rotation = (player.rotation + dir + states) % states;
    if (collide(grid, player)) {
        player.rotation = oldRotation;
    }
}

let areDelayCounter = 0;
let isWaitingForARE = false;

function playerDrop() {
    if (isWaitingForARE) return;

    player.pos.y++;
    if (collide(grid, player)) {
        player.pos.y--;
        merge(grid, player);
        gridSweep();
        isWaitingForARE = true;
        areDelayCounter = 0;
        return true;
    }
    dropCounter = 0;
    return false;
}

function gridSweep() {
    let linesCleared = 0;
    outer: for (let y = grid.length - 1; y >= 0; --y) {
        for (let x = 0; x < grid[y].length; ++x) {
            if (grid[y][x] === 0) {
                continue outer;
            }
        }
        const row = grid.splice(y, 1)[0].fill(0);
        grid.unshift(row);
        ++y;
        linesCleared++;
    }

    if (linesCleared > 0) {
        const lineScores = [0, 40, 100, 300, 1200];
        score += lineScores[linesCleared] * (level + 1);
        lines += linesCleared;
        if (Math.floor(lines / 10) > level) {
            level++;
        }
    }
    updateScore();
}

function updateScore() {
    document.getElementById('score').innerText = score.toString().padStart(6, '0');
    document.getElementById('lines').innerText = lines.toString().padStart(3, '0');
    document.getElementById('level').innerText = level.toString().padStart(2, '0');
}

function updateStats() {
    for (const piece in pieceStats) {
        document.getElementById('stat-' + piece).innerText = pieceStats[piece].toString().padStart(3, '0');
    }
}

const GRAVITY_FRAMES = [48, 43, 38, 33, 28, 23, 18, 13, 8, 6, 5, 5, 5, 4, 4, 4, 3, 3, 3, 2];

function getDropInterval() {
    const frames = GRAVITY_FRAMES[Math.min(level, GRAVITY_FRAMES.length - 1)] || 1;
    return (frames / 60) * 1000;
}

let dropCounter = 0;
let lastTime = 0;

// DAS implementation
let dasCounter = 0;
let dasDelay = (16 / 60) * 1000;
let dasRepeat = (6 / 60) * 1000;
let dasDir = 0;

function draw() {
    context.fillStyle = '#000';
    context.fillRect(0, 0, canvas.width, canvas.height);

    const palette = PALETTES[level % 10];
    drawMatrix(grid, { x: 0, y: 0 }, palette);
    if (!isWaitingForARE && !isGameOver) {
        drawMatrix(TETROMINOES[player.type][player.rotation], player.pos, palette, player.type);
    }

    drawNext(palette);

    if (isGameOver) {
        context.fillStyle = 'rgba(0,0,0,0.5)';
        context.fillRect(0, 0, canvas.width, canvas.height);
        context.fillStyle = '#fff';
        context.font = '16px "Press Start 2P"';
        context.textAlign = 'center';
        context.fillText('GAME OVER', canvas.width / 2, canvas.height / 2);
    }
}

function drawMatrix(matrix, offset, palette, type) {
    matrix.forEach((row, y) => {
        row.forEach((value, x) => {
            if (value !== 0) {
                const blockType = type || value;
                // NES blocks have a specific 3-color look, but we'll use level-based colors
                context.fillStyle = palette.primary;
                if ('TZI'.includes(blockType)) context.fillStyle = palette.primary;
                if ('JS'.includes(blockType)) context.fillStyle = palette.secondary;
                if ('LO'.includes(blockType)) context.fillStyle = '#fff';

                context.fillRect((x + offset.x) * BLOCK_SIZE, (y + offset.y) * BLOCK_SIZE, BLOCK_SIZE, BLOCK_SIZE);
                context.strokeStyle = '#000';
                context.strokeRect((x + offset.x) * BLOCK_SIZE, (y + offset.y) * BLOCK_SIZE, BLOCK_SIZE, BLOCK_SIZE);
                // Inner highlight
                context.fillStyle = 'rgba(255,255,255,0.3)';
                context.fillRect((x + offset.x) * BLOCK_SIZE + 2, (y + offset.y) * BLOCK_SIZE + 2, BLOCK_SIZE - 4, BLOCK_SIZE - 4);
            }
        });
    });
}

function drawNext(palette) {
    nextContext.fillStyle = '#000';
    nextContext.fillRect(0, 0, nextCanvas.width, nextCanvas.height);
    if (player.next) {
        const matrix = TETROMINOES[player.next][0];
        const offsetX = (nextCanvas.width / BLOCK_SIZE - matrix[0].length) / 2;
        const offsetY = (nextCanvas.height / BLOCK_SIZE - matrix.length) / 2;
        drawMatrixOnContext(nextContext, matrix, { x: offsetX, y: offsetY }, palette, player.next);
    }
}

function drawMatrixOnContext(ctx, matrix, offset, palette, type) {
    matrix.forEach((row, y) => {
        row.forEach((value, x) => {
            if (value !== 0) {
                ctx.fillStyle = palette.primary;
                ctx.fillRect((x + offset.x) * BLOCK_SIZE, (y + offset.y) * BLOCK_SIZE, BLOCK_SIZE, BLOCK_SIZE);
                ctx.strokeStyle = '#000';
                ctx.strokeRect((x + offset.x) * BLOCK_SIZE, (y + offset.y) * BLOCK_SIZE, BLOCK_SIZE, BLOCK_SIZE);
            }
        });
    });
}

function update(time = 0) {
    const deltaTime = time - lastTime;
    lastTime = time;

    if (isGameOver) {
        draw();
        return;
    }

    if (isWaitingForARE) {
        areDelayCounter += deltaTime;
        if (areDelayCounter >= (10 / 60) * 1000) {
            isWaitingForARE = false;
            resetPlayer();
        }
    } else {
        // DAS logic
        if (dasDir !== 0) {
            dasCounter += deltaTime;
            if (dasCounter >= dasDelay) {
                if ((dasCounter - dasDelay) % dasRepeat < deltaTime) {
                    playerMove(dasDir);
                }
            }
        }

        dropCounter += deltaTime;
        if (dropCounter > getDropInterval()) {
            playerDrop();
        }
    }

    draw();
    requestAnimationFrame(update);
}

document.addEventListener('keydown', event => {
    if (isGameOver) return;
    if (event.key === 'ArrowLeft') {
        if (playerMove(-1)) {
            dasDir = -1;
            dasCounter = 0;
        }
    } else if (event.key === 'ArrowRight') {
        if (playerMove(1)) {
            dasDir = 1;
            dasCounter = 0;
        }
    } else if (event.key === 'ArrowDown') {
        if (playerDrop()) {
            // Already handled in playerDrop
        } else {
            score++;
            updateScore();
        }
    } else if (event.key === 'x' || event.key === 'ArrowUp') {
        playerRotate(1);
    } else if (event.key === 'z') {
        playerRotate(-1);
    }
});

document.addEventListener('keyup', event => {
    if (event.key === 'ArrowLeft' && dasDir === -1) {
        dasDir = 0;
    } else if (event.key === 'ArrowRight' && dasDir === 1) {
        dasDir = 0;
    }
});

resetPlayer();
updateScore();
update();
