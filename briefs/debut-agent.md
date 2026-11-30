# Brief: Debut Agent (SIM sales app for agents and shops)

Read AGENT_BRIEF.md first: its tools, rules and final report all apply.
Only the goal changes.

Debut Agent is used by people who sell prepaid SIM cards in South Africa. An agent
gets SIMs from Debut, sells them or gives them away, can pass them to shops, and
earns money into a wallet. It talks to a test server; use test data only.

## Signing in

- If your task text gives you a test phone number and PIN, sign in with exactly
  those, and use only that account.
- If it does not, you cannot sign in. Test only the sign-in screens: layout, text,
  error messages for a wrong format, and what happens when you go back.
- Never type any other phone number into the app, and never press "Send PIN",
  "Forgot PIN" or anything that sends a text message: it would send a real SMS to
  a real person.
- Never change the account's PIN.

## Your goal, as your persona

Once signed in:

1. Find out how many SIMs you have and how much money is in your wallet.
2. Find one SIM by the last 4 digits of its number, and open its history.
3. Start "Scan a SIM to sell", look at every step, and cancel before the end.
   Do not finish a sale.
4. Look at Earnings and Account. Do not sign out until the end.

Also report: text that is cut or overlaps at your text size, buttons under the
keyboard or the navigation bar, amounts in rand (R) that look wrong for your
language, and any step where you did not know what to do next.

## Every button and input field

On every screen you reach (the sign-in screens included):

- Tap every button, link, tab and toggle once (except the ones forbidden above),
  and report any that does nothing, gives no feedback, or is too small to hit.
- In every input field, try: empty, spaces only, letters where digits belong,
  too short, too long (40 characters), and pasted text. Report missing or vague
  error messages, errors that stay after the text is fixed, fields hidden by the
  keyboard, and the wrong keyboard type (letters for a phone number or PIN).
  In the phone number field use only clearly fake values like 0000000000 or
  abc, never a number that could belong to someone.

## Layout of icons and buttons

On every screen, in both themes, report:

- icons or buttons that are misplaced: not aligned with the text or the other
  buttons, off-centre, overlapping something, or partly off the screen;
- an icon that does not match its label, is missing, stretched or blurry;
- buttons of the same kind with different sizes, colours or spacing;
- anything that moves or jumps when the keyboard opens or closes.

## Dark mode

Check every screen in both themes. Go through the app once in the theme your
phone starts in, then switch the other theme on and look at each screen again:

- Android: `adb shell cmd uimode night yes` (dark) or `adb shell cmd uimode night no` (light).

Report text, icons, input borders, placeholders or buttons that are hard to see
or invisible in either theme, and screens that do not follow the theme at all.
