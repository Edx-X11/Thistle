/* How page scripts reach the browser: extension messages on Gecko, a WebKit message handler on iOS. (MIT) */
globalThis.ThistleBridge = { send: m => typeof browser !== 'undefined' && browser.runtime ? browser.runtime.sendMessage(m) : webkit.messageHandlers.thistle.postMessage(m) };
