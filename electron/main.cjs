// Desktop shell: shows the built web app (dist/) in its own window.
const { app, BrowserWindow, Menu, net, protocol, shell } = require('electron');
const fs = require('node:fs');
const path = require('node:path');
const { pathToFileURL } = require('node:url');

const DIST = path.join(__dirname, '..', 'dist');
const smokeTest = process.env.TILEFORGE_SMOKE_TEST;

// A real origin instead of file://.
protocol.registerSchemesAsPrivileged([
  { scheme: 'app', privileges: { standard: true, secure: true, supportFetchAPI: true } },
]);

function createWindow() {
  const window = new BrowserWindow({
    width: 1360,
    height: 900,
    minWidth: 900,
    minHeight: 600,
    show: !smokeTest,
    backgroundColor: '#020618',
    title: 'TileForge',
  });
  window.webContents.setWindowOpenHandler(({ url }) => {
    if (url.startsWith('https:')) shell.openExternal(url);
    return { action: 'deny' };
  });
  window.loadURL('app://tileforge/index.html');
  return window;
}

/** Used by CI: checks that the packaged app renders and draws tiles. */
async function runSmokeTest(window) {
  const finish = (code, message) => {
    fs.writeFileSync(smokeTest, message);
    app.exit(code);
  };
  setTimeout(() => finish(1, 'timeout'), 60000);
  window.webContents.once('did-fail-load', (_e, code, text) => finish(1, `load failed: ${code} ${text}`));
  window.webContents.once('did-finish-load', async () => {
    try {
      const result = await window.webContents.executeJavaScript(`(async () => {
        await new Promise((r) => setTimeout(r, 1500));
        const canvas = document.querySelector('canvas');
        const data = canvas.getContext('2d').getImageData(0, 0, canvas.width, canvas.height).data;
        if (!data.some((v, i) => i % 4 === 3 && v > 0)) throw new Error('tiles were not drawn');
        const title = document.querySelector('h1')?.textContent;
        if (title !== 'TileForge') throw new Error('UI did not render');
        return 'ok: UI rendered, tiles drawn';
      })()`);
      finish(0, result);
    } catch (error) {
      finish(1, String(error));
    }
  });
}

app.whenReady().then(() => {
  protocol.handle('app', (request) => {
    const file = path.join(DIST, decodeURIComponent(new URL(request.url).pathname));
    if (!file.startsWith(DIST + path.sep)) return new Response('Forbidden', { status: 403 });
    return net.fetch(pathToFileURL(file).toString());
  });
  Menu.setApplicationMenu(null);
  const window = createWindow();
  if (smokeTest) runSmokeTest(window);
});

app.on('window-all-closed', () => app.quit());
