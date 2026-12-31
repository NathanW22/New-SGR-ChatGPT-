import 'dart:convert';
import 'campaign_folder.dart';
import 'contact_book.dart';
import 'social.dart';

const relayModes = [
  'Request a callback',
  'Send a message',
  'Open a live channel'
];

JsonMap requestRelay(JsonMap book, int index, String mode, String message) => {
      'type': 'sgr-relay-1',
      'checkpoint': book['checkpoint'],
      'index': index,
      'recipient': book['contacts'][index]['name'],
      'channel': book['contacts'][index]['channel'],
      'mode': mode,
      'message': message.trim(),
    };

/// A relay spends one narrative turn at this instant. It never simulates the
/// contact's consent, dialogue, intelligence, location or a completed favor.
JsonMap attemptRelay(FolderCampaign folder, JsonMap request,
    {required bool commit}) {
  final current = folder.load();
  if (request['checkpoint'] != current['sha256'])
    throw StateError('This contact list is out of date. Reopen Contacts.');
  if (folder.ui()?['pending'] != null)
    throw StateError('Finish the UI edit first.');
  final book = contactBook(current, internal: true, withArt: false);
  final i = request['index'],
      mode = request['mode'],
      message = request['message'];
  if (i is! int ||
      i < 0 ||
      i >= book['contacts'].length ||
      !relayModes.contains(mode) ||
      message is! String ||
      message.length > 320 ||
      (mode == relayModes[1] && message.trim().isEmpty) ||
      (mode != relayModes[1] && message.isNotEmpty) ||
      campaignDigest(request) !=
          campaignDigest(requestRelay(book, i, mode, message))) {
    throw const FormatException(
        'Review the recipient, channel, mode and message.');
  }
  final c = book['contacts'][i];
  if (c['blocked'] != null) throw StateError(c['blocked']);
  final recipient = c['contact_id'] as String;
  if (statedLimits(current['records'], recipient, shared: false)
      .contains('CONTACT')) {
    throw StateError('Channel unavailable');
  }
  final name = c['name'], route = c['channel'];
  if (!commit)
    return {
      'recipient': name,
      'channel': route,
      'mode': mode,
      'message': message,
      'turns': 1
    };
  final action = 'Attempt comm relay to $name via $route · $mode' +
      (message.isEmpty ? '' : ' · ' + jsonEncode(message));
  // Stable for a contact at this checkpoint. Editing a message cannot reroll it.
  final roll = int.parse(
          campaignDigest([current['sha256'], c['contact_id'], route])
              .substring(0, 6),
          radix: 16) %
      100;
  final desk =
      RegExp('inbox|mailbox|desk|terminal|beacon', caseSensitive: false)
          .hasMatch(route);
  final live = mode == relayModes[2];
  final status = roll < 15
      ? 'failed'
      : roll < 35
          ? 'busy'
          : live && desk
              ? 'unanswered'
              : live
                  ? 'ringing'
                  : 'queued';
  final result = roll < 15
      ? 'The signal breaks before the relay can confirm a connection.'
      : roll < 35
          ? 'A busy tone cuts across the channel. Nothing gets through.'
          : live && desk
              ? 'The service accepts recorded traffic only. The live request closes unanswered.'
              : live
                  ? 'The call tone sounds in your earpiece. The line is ringing. No one has answered yet.'
                  : mode == relayModes[0]
                      ? 'The relay queues your callback request. There is no answer yet.'
                      : 'The relay accepts the message into its outbound queue. Delivery is unconfirmed.';
  final prose = '$name · $route\n$result';
  final scene = current['records']['context_pack'];
  final next = <String>[
    if (live && roll >= 35 && !desk)
      'Hold the connection and listen for an answer'
    else
      'Check for a return signal from $name',
    'Review the channel log before trying another route',
    for (final item in (scene['choices'] as List? ?? []).whereType<String>())
      if (item.trim().isNotEmpty) item,
    'Check your surroundings',
    'Look over the current objective',
    'Review your last report',
    'Return to your previous position',
    'Scan for movement',
    'Check your equipment'
  ];
  final used = <String>{};
  final saved = folder.commitScene(
      expected: current,
      action: action,
      prose: prose,
      objective: scene['objective'] ?? scene['loc'],
      choices:
          next.where((s) => used.add(s.trim().toLowerCase())).take(6).toList(),
      relay: RelayOutcome(
          c['contact_id'], route, status, message.isEmpty ? mode : message),
      contactId: c['contact_id']);
  return {
    'result': prose,
    'status': status,
    'revision': saved['revision'],
    'checkpoint': saved['sha256']
  };
}
