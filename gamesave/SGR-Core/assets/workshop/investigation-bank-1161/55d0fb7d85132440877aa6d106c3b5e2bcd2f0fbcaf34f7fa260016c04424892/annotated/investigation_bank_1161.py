"""Compile original investigation hooks and the reviewed Accord stage owners."""
from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
# title, hook, contested entry, witness, record, independent trace, subject, location
ROWS = {
    'freight': ('The second seal',
        'Two different crews have signed for the same consignment. Inside the crate, loose bolts rattle against a false floor.',
        'the second release', 'freight porter', 'dispatch ribbon', 'loader counter', 'release agent', 'any'),
    'relief': ('The empty ward',
        'A clinic keeps billing for a ward that went dark last month. Tonight a delivery of fresh blankets turns up at its locked doors.',
        'the final admission', 'night orderly', 'ward register', 'bed pressure sensor', 'billing agent', 'any'),
    'payroll': ('A dead shift draws pay',
        'Half a shift of missing workers collected pay today. The coins are still warm in a sealed counting tray.',
        'the wage withdrawal', 'pay clerk', 'payroll strip', 'cash drawer journal', 'shift paymaster', 'any'),
    'relay': ('Seven seconds of silence',
        'An emergency call ends in seven seconds of dead air. The response crew insists the caller withdrew the request.',
        'the cancellation', 'relay operator', 'signal spool', 'repeater buffer', 'relay supervisor', 'any'),
    'debt': ('A price on the wrong door',
        'A collector has posted a debt notice on a shelter. The embossed signature belongs to a trustee who never learned to write.',
        'the transfer of debt', 'shelter steward', 'debt instrument', 'stamp press counter', 'collections officer', 'any'),
    'warrant': ('The borrowed badge',
        'An unmarked escort presents a custody order. The seal looks right, but the paper smells of fresh solvent.',
        'the custody authorization', 'intake clerk', 'custody slate', 'seal reader', 'escort captain', 'any'),
    'lease': ('The hour before bidding',
        'At Coronet the reserve berth has an owner before the auction bell. A tug waits outside the fuel boom with its last engine running.',
        'the reserve lease', 'Coronet bid clerk', 'sealed tender', 'auction clock', 'lease officer', 'Corellia'),
    'pylon': ('A lap before dawn',
        'The Nine Pylons race marshal has paid out two winners. Both pilots produce the same image of the finish line.',
        'the winning lap', 'track marshal', 'finish strip', 'pylon timing drum', 'payout steward', 'Corellia'),
    'intake': ('A cell with two shadows',
        'On Kaelor one bunk receives two meals. The second tray comes back empty even on days the cell is sealed.',
        'the second intake', 'galley orderly', 'intake register', 'meal hatch counter', 'transport officer', 'Kaelor'),
    'senate': ('The aide who signed twice',
        'A Senate aide has signed two contradictory relief orders in the same hour. One signature is still wet; the other was filed before the aide reached Coruscant.',
        'the second relief order', 'annex usher', 'relief order slate', 'lift arrival log', 'signing aide', 'Coruscant'),
    'spire': ('A lift that stops nowhere',
        'On Nar Shaddaa a service lift keeps stopping at a floor the tower does not admit to having. Someone is paying the toll in unmarked chits.',
        'the unlisted stop', 'lift tender', 'toll chit ledger', 'cable tension counter', 'toll collector', 'Nar Shaddaa'),
    'clan_tally': ('Beskar by the wrong weight',
        'At Sundari a clan tally records beskar ingots heavier than the forge poured. The smith swears the scale was honest yesterday.',
        'the overweight tally', 'forge apprentice', 'clan tally plate', 'forge scale counter', 'tally keeper', 'Mandalore'),
    'procession': ('The banner carried twice',
        'In Theed the same festival banner has been carried past the palace steps twice in one procession. The second bearer wore a guard uniform that fits nobody on the roster.',
        'the second banner pass', 'procession marshal', 'guard roster slate', 'palace step camera spool', 'uniform issuer', 'Naboo'),
    'batch': ('A batch with two numbers',
        'On Kamino one gestation batch carries two contract numbers. Both buyers have paid, and the cloners are politely waiting to see which army complains first.',
        'the double-numbered batch', 'gestation technician', 'contract batch slate', 'nutrient feed counter', 'contract registrar', 'Kamino'),
    'gallery': ('The lease below the hall',
        'Below Alderaan delegate hall a crystal gallery lease was signed by a delegate who died last season. The chimes below the gallery have started sounding at signing hours.',
        'the posthumous lease', 'cave guide', 'gallery lease slate', 'chime resonance log', 'lease broker', 'Alderaan'),
    'canopy': ('A debt paid in sap',
        'On Kashyyyk a canopy toll was paid in marked sap casks that the platform ledger records as honour debt, not cargo. The casks are heavier than sap explains.',
        'the sap-cask toll', 'platform rigger', 'toll ledger bark', 'lift winch counter', 'toll factor', 'Kashyyyk'),
    'tribute': ('Tribute counted by candlelight',
        'At the Hutt court the tribute count happens twice: once for the ledger, once by candlelight for someone off the books. The second count is always smaller.',
        'the candlelight count', 'tribute scribe', 'court tribute ledger', 'vault door counter', 'counting-house factor', 'Nal Hutta'),
    'roll_call': ('The roll call answers itself',
        'On Raxus Prime the parliament roll call rattles from broken speakers and one dead delegate keeps answering present. Separatist clerks have started leaving his seat warm.',
        'the answering delegate', 'parliament clerk', 'roll call slate', 'speaker relay buffer', 'roll keeper', 'Raxus Prime'),
    'foundry_count': ('Droids counted before waking',
        'On Geonosis a foundry shift counted a full droid legion before the activation racks were powered. The extra battalion exists on every ledger and nowhere on the floor.',
        'the pre-counted legion', 'foundry counter', 'activation ledger', 'rack power counter', 'shift registrar', 'Geonosis'),
    'salvage_claim': ('A wreck claimed by its crew',
        'On Jakku a capital-ship wreck has been claimed in the names of its dead crew. The scavenger exchange honoured the claim because the hull stamps match perfectly.',
        'the dead-crew claim', 'exchange clerk', 'salvage claim slate', 'hull stamp press counter', 'claim broker', 'Jakku'),
    'charter': ('The charter with no charter',
        'On Etti IV a Corporate Sector charter desk issued a trading charter to a company that exists only inside its own filing cabinet. Its ships, however, keep arriving.',
        'the cabinet company charter', 'charter desk clerk', 'charter filing slate', 'dock arrival counter', 'charter registrar', 'Etti IV'),
}


def build():
    data = json.loads((ROOT/'test/fixtures/aegis_accord.json').read_bytes())
    fields = 'title hook entry witness record trace subject zone'.split()
    jobs = {k:dict(zip(fields, row, strict=True)) for k,row in ROWS.items()}
    owners = {v['stage']:v['owner'] for v in data['warrant_lifecycle']}
    return (json.dumps(dict(recipe='investigation-bank-1161', cases=jobs, officers=owners),
                       indent=2, ensure_ascii=False, sort_keys=True)+'\n').encode()


if __name__ == '__main__':
    if sys.argv[1:]==['--verify']:
        if (ROOT/'assets/intel_cases.json').read_bytes()!=build():
            raise ValueError('Investigation bank drift')
    elif len(sys.argv)==1:
        sys.stdout.buffer.write(build())
    else:
        raise SystemExit('Use --verify or redirect stdout to assets/intel_cases.json')

# SGR ASSET SKILL 1
# investigation-bank-1161@55d0fb7d85132440877aa6d106c3b5e2bcd2f0fbcaf34f7fa260016c04424892
# Output SHA-256 1756e086c73b9a450977c3413ff9e23c1731f991420ccc7e56f0dc4d50a1ea0a
# Tool Dart 3.14.4 and Python 3
# Source status source
# How Run python3 -B skills/investigation_bank_1161.py to rebuild the scenario bank and approved stage owners. Compare using --verify.
# Original source. No parent asset skills.
# Provides [data] Location locks, records, sources, reference clocks and Accord signatories.
# See stamp.json for settings, input order and exact source hashes.
