import 'dart:convert';
import '../../lib/core/contact_book.dart';

void main() =>
    print(const JsonEncoder.withIndent('  ').convert(contactArtIndex()));
