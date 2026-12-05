"""Illustrative workflow snapshots, never real patient/staff activity."""

TEMPLATES = [
    dict(key='hearing-draft', title='Written summary for a routine visit',
         scenario='Compare a written-summary preference with its original recording, one excerpt at a time.',
         sample='hearing', status='draft', checked=1),
    dict(key='access-reply', title='Interpreter and arrival arrangements',
         scenario='Keep interpreter preferences, transport timing and written instructions in one conversation.',
         sample='access', status='needs_reply', questions=[
             ('Would an appointment after the nine o’clock bus arrival be easier?', 'Yes. Please leave enough time to walk from the bus stop.'),
             ('Which language would you prefer for the interpreter?', '')]),
    dict(key='medicine-confirmed', title='Medication label to discuss',
         scenario='Keep an uncertain medication strength visible while preparing to discuss the label.',
         sample='medicine', status='patient_confirmed'),
    dict(key='hearing-ready', title='Printed notes to take home',
         scenario='Confirm how a printed summary can be taken home and shared after the visit.',
         sample='hearing', status='ready', questions=[
             ('Would you prefer a printed summary rather than a phone call?', 'A printed summary, please. My sister can read it with me.')]),
    dict(key='timing-locked', title='Friday appointment preparation',
         scenario='A finished example keeps the duration, the negation and the timing preference together.',
         sample='timing', status='locked', questions=[
             ('Is Friday afternoon a preference rather than a booked appointment?', 'Yes. Nothing has been booked; it is only my preference.')]),
    dict(key='fresh-draft', title='Start a new voice note',
         scenario='Try recognition yourself using one of the bundled fictional voice notes.',
         sample=None, status='draft', checked=0),
    dict(key='access-confirmed', title='Getting the next steps in writing',
         scenario='Review a request for an interpreter, a bus arrival time and written next steps.',
         sample='access', status='patient_confirmed'),
    dict(key='medicine-reply', title='Clarify an uncertain medication strength',
         scenario='Use written clarification to discuss bringing a medicine label, without inventing a dose.',
         sample='medicine', status='needs_reply', questions=[
             ('Could you bring the medicine label or a clear photograph to discuss at the appointment?', '')]),
]

CATEGORIES = {
    'timing': ['Timing', 'Concern', 'Timing'],
    'access': ['Access need', 'Timing', 'Access need'],
    'medicine': ['Medication note', 'Medication note', 'Question'],
    'hearing': ['Access need', 'Access need', 'Access need'],
}
