// ==UserScript==
// @name         Chess.com OBS Move Counter
// @namespace    ChessOBS
// @version      1.0
// @description  Sends the current move number to OBS and reconnects automatically.
// @match        https://www.chess.com/*
// @grant        GM_xmlhttpRequest
// @grant        unsafeWindow
// @connect      127.0.0.1
// @sandbox      raw
// @run-at       document-idle
// ==/UserScript==

(function () {
    'use strict';

    const URL = 'http://127.0.0.1:8765/move';
    const POLL_MS = 250;
    const HEARTBEAT_MS = 2000;
    const RETRY_MS = 1000;
    const TIMEOUT_MS = 1500;

    let lastMove = null;
    let lastSent = -Infinity;
    let retryAt = 0;
    let pending = false;
    let connected = false;
    let lastConnectionError = null;
    let lastBoardError = null;

    console.log('[Chess OBS] Script started (v1.0)');

    function update() {
        if (pending) return;

        let move;
        try {
            const board = unsafeWindow.document.querySelector('wc-chess-board');
            if (!board) throw new Error('Chessboard not found');
            if (typeof board.game?.getFEN !== 'function') {
                throw new Error('Game interface not found');
            }
            const parts = board.game.getFEN().trim().split(/\s+/);
            move = Number(parts[5]) - (parts[1] === 'w' ? 1 : 0);
            if (parts.length !== 6 || !['w', 'b'].includes(parts[1]) ||
                !Number.isSafeInteger(move) || move < 0 || move > 999999999999) {
                throw new Error('Invalid FEN move number');
            }
            lastBoardError = null;
        } catch (error) {
            const message = String(error.message || error);
            if (message !== lastBoardError) {
                console.warn('[Chess OBS] ' + message);
                lastBoardError = message;
            }
            return;
        }

        const now = performance.now();
        if (now < retryAt) return;
        if (connected && move === lastMove && now - lastSent < HEARTBEAT_MS) return;

        pending = true;
        let finished = false;

        function failed(reason) {
            if (finished) return;
            finished = true;
            pending = false;
            connected = false;
            retryAt = performance.now() + RETRY_MS;
            if (reason !== lastConnectionError) {
                console.warn('[Chess OBS] ' + reason + '. Retrying automatically.');
                lastConnectionError = reason;
            }
        }

        try {
            GM_xmlhttpRequest({
                method: 'POST',
                url: URL,
                headers: {
                    'Content-Type': 'text/plain',
                    'X-Chess-OBS': 'move-counter'
                },
                data: String(move),
                timeout: TIMEOUT_MS,

                onload: response => {
                    if (finished) return;
                    if (response.status !== 204) {
                        failed('HTTP error: ' + response.status);
                        return;
                    }
                    finished = true;
                    pending = false;
                    if (!connected) console.log('[Chess OBS] Connected to OBS');
                    if (!connected || move !== lastMove) {
                        console.log('[Chess OBS] Move sent: ' + move);
                    }
                    connected = true;
                    lastMove = move;
                    lastSent = performance.now();
                    retryAt = 0;
                    lastConnectionError = null;
                },
                onerror: () => failed('OBS not reachable'),
                ontimeout: () => failed('Connection timed out'),
                onabort: () => failed('Request aborted')
            });
        } catch (error) {
            failed('Request failed: ' + String(error.message || error));
        }
    }

    update();
    setInterval(update, POLL_MS);
})();
