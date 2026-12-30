const sgrVersion = '1.12.0';
bool isGameUpdate(String? input) =>
    RegExp(r'^update\s+game[.!]?$', caseSensitive: false)
        .hasMatch(input?.trim() ?? '');
const updateHelp =
    'Maintenance command. Close SGR and attach the release ZIP in a file-enabled AI chat with access to this campaign. Say “update game”. The host follows UPDATE-GAME.md. No turn spent.';
