# Gazment Selman

**Field Notes After Dark**

**Make it easier to use. Leave it harder to break.**

I build and test open-source software, including whether contributors can reach and open instructions using only a keyboard.

## Field note 01 · One Meal Forward

**Better tools for the people fighting hunger.** We build accessible tools for food-relief teams. This is a volunteer-led, open-source organization. I founded One Meal Forward.

### Help test keyboard navigation

**[Try the One Meal Forward keyboard-only test](https://github.com/onemealforward/omf/issues/24)**. This is a volunteer contributor task, not a food assistance request. Use only your keyboard to find a task and its contribution guide. As you press Tab, can you tell which link has focus? Look for an outline or another visible change. No coding needed. If you want to share what happened, note your browser and the first step where you got stuck. Posting on GitHub requires sign-in.

Project links: [Visit the site](https://onemealforward.dev/) · [See the code](https://github.com/onemealforward/omf)

<img src="./assets/way-forward.gif" width="1000" alt="">

<img src="./assets/field-notes.gif" width="1000" alt="">

## Field notes 02–03 · Fixes you can inspect

The flagship is an invitation to test. The two entries below show what happened when we tested past assumptions and left a fix behind.

### FreeSnitch · DNS restart

My patch makes FreeSnitch wait for the old DNS listeners to stop before it tries to bind again. [FreeSnitch PR #818](https://github.com/isaaclins/freesnitch/pull/818) · **Merged upstream**

<img src="./assets/freesnitch.gif" width="1000" alt="">

### LAS Recomp · macOS executable loading

I added a CI check that runs the bundled macOS executable and fails if a required library can’t load. It doesn’t test the GUI or gameplay. [LAS Recomp PR #420](https://github.com/peiikai/LASRecomp/pull/420) · **Merged upstream**

<img src="./assets/profile-diff.gif" width="1000" alt="">

## How I work

**Reproduce the problem → fix it → leave a test behind.**

For example, the LAS Recomp check runs the built executable rather than stopping at compilation.

### Elsewhere

[LinkedIn](https://www.linkedin.com/in/gazment/) · [ORCID](https://orcid.org/0009-0009-4604-9188)

