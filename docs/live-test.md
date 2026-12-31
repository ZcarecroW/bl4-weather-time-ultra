# Live test

What only the running game can show, most important first. Solo first, then with a friend. Version 0.12.0 was tried by the owner on 2026-12-30 ("everything seems to work"), and again later that day (stories: weathers changed too often and sometimes with a cut), except for the light, rows L1 to L11. Version 0.17.0 had a quick look on 2026-12-31 ("everything looks pretty good so far"), without going through the rows. L1 to L11, N1 to N9, P1 to P3, E1 to E7, Q1 to Q13, R1 to R8 and S1 to S4 are new.

**Before:** copy your saves (`Documents/My Games/Borderlands 4/Saved/SaveGames`). Remove other weather or time mods. If something looks wrong: `Borderlands 4/OakGame/Binaries/Win64/Plugins/unrealsdk.log`, lines with `weather_time_ultra`.

| # | Do | Expected | If not |
|---|---|---|---|
| G1 | World logic off, the Fadefields at noon with a clear sky, stand on a meadow with rocks and a building in view. Choose "Snow", watch the ground for a minute | nothing for some seconds, then the snow grows slowly for about half a minute, first on flat ground; nothing jumps, walls stay free | film it if you can; `wtu` ("ground") at that moment |
| G2 | From there "Clear" | it melts within some seconds, nothing jumps | |
| G3 | The same with "Wall of dust", "Sleet", "Global" weathers such as "Snow in summer" and "Noon dust" | sand comes in patches that grow; with a combination the time of day leaps, and the snow settles afterwards | which one jumps, and when |
| G4 | Terminus Range: "Clear", "Heavy snow", "Overcast", "Clear" | the snow that belongs there does not vanish before more comes; with "Overcast" it goes softly, and afterwards it comes back slowly | |
| G4b | From the Fadefields look at a snowy peak far away, then "Whiteout" | the peak keeps its snow the whole time | which weather, when it goes |
| G4c | "Hurricane", wait until the ground is wet, then "Mud rain", then "Whiteout" | the ground never dries or gets wet in one step | when |
| G5 | Walk from the Fadefields into the Terminus Range with "Snow", then with "The game decides" | nothing vanishes and nothing jumps at the border | where, which weather |
| G6 | **As a guest with the mod, or with a friend who has it:** the host chooses "Whiteout", then "Clear" | the snow settles and melts on both PCs | who sees what |
| R1 | Page Time, loop "Quick", then choose a weather while the sun goes backwards (0.18.1) | the loop rests until the weather is there, then goes on; the clock in the window and the sky show the same time | what the window says, what the sky shows |
| R2 | **With a friend:** own speed, day 1x, night 0.25x, wait for dusk (20:12) | the clock goes on over the border without a stop | `wtu`, how long it stood |
| R3 | Double click on "Always day" while time is frozen | the question comes and stays until you answer it | |
| R4 | Close the window with Escape while you are down or dead, then get up | the mouse turns the view as always | |
| Q1 | New weather file, open world. Weather, "Quiet skies": five that say "seen best by day" at noon, five at midnight | each looks like its name and its colours in the column on the right; gentle, never dull | name + what is wrong: too bright, too dark, too weak, like an ordinary day |
| Q2 | Ten older new weathers that you know: aurora, eclipse, ring of fire, wall of dust, hurricane, milk fog, noir, vaporwave, red giant, polar night | better than before, or at least as good | name + what was better before |
| Q3 | Stories on, "Quiet time between two" 3, then 15 minutes of play | between two stories slow, unusual skies; no ordinary day or night | `wtu` at that moment |
| Q4 | "Quiet stretches" off, 15 minutes | one story follows the other, no pause, no cut | |
| Q5 | Evening in the open world with a new weather that glows (Honey light, Giant sun), wait for sunset, then sunrise | the glow goes out and comes back without a flash | which weather, which hour |
| Q6 | **Friend without the weather file:** Violet aurora, Aurora, Golden rain, Wall of dust, Nebula, one after another, he says what he sees | something of the same colour and strength; with "Similar sky" closer than without | name + what he sees |
| Q7 | The same on your side, "Similar sky for friends" on and off while a new weather is there | you notice nothing, or nearly nothing | which weather, what changed |
| Q8 | With that friend: change three times between new weathers | you never see the game's own weather in between | |
| Q9 | With that friend: "Colour veil for friends" on, Ultraviolet, then Rain | a faint colour on his screen, gone with Rain; also gone when you switch it off or change the map; menus and scenes are not in the way | what stays, too strong or too weak |
| Q10 | Settings, "Check for updates" | an answer within a few seconds, the game does not stutter; without a connection a sentence that says so | `wtu`, does a firewall ask? |
| Q11 | "Open the download page" | your browser opens the page with the releases | |
| Q12 | `Viola_P`, `Harp_P`, `Mandolin1_P` or `Tuba_P`: Aurora at night, then "The game decides", wait two minutes | the sky of the map comes back completely | what stays: northern lights, a colour (known gap, see how-it-works.md) |
| Q13 | A combination such as "Frozen desert" in the Fadefields, travel far into another region, switch the mod off there, travel back | after a few seconds the Fadefields have their own sky again | `wtu`: does it name regions that are not loaded? |
| L1 | Noon, open world. Start page, "Make it night" | sky **and** world get dark within about two seconds: ground, walls, your weapon | say what stays bright and for how long; `wtu` |
| L2 | "Freeze time", then Time, Noon, then Time, Midnight | the same with frozen time, and it stays right | |
| L3 | Pull the sun quickly from noon to midnight and let go | the world follows, at most two seconds late | |
| L4 | Clear at noon, then Thunder fury | the world gets darker together with the sky | |
| L5 | Rewind for ten seconds through a whole day | light follows without flicker | note the time of day |
| L6 | **Friend without the mod:** L1 and L2 | dark for him too, a second or two later | tell whether time was frozen |
| L7 | **With that friend:** noon, then Time, the loop "Endless blue hour" | the light is right for both within three seconds, not after minutes | which loop, how long |
| L8 | Freeze at night, then let the friend join | half a minute later his world is dark, too | what stays bright |
| L10 | "Freeze time", then a weather; the same with own speed 0.2x and 20x, and in three stories | it fades in, no cut; with frozen time the shadows creep a little and come back | which clock, which weather |
| L11 | Two stories from beginning to end | each weather stays about three minutes; after a storm it gets calm | which one is too short or too long |
| L9 | Loop "Endless sunset" until the sun goes back (after about 16 minutes), look at a long shadow | it moves a small step every two seconds; not disturbing | say if it is |
| P1 | Freeze time at noon, open the photo mode and pull its time slider to night | sky and world get dark and stay so; after leaving, it is noon again | whether the slider jumps back, and whether the ground stays bright |
| P2 | "Make it night", then Escape within a second, wait ten seconds, go on | the world is dark two seconds later | |
| P3 | Lottery with 1 minute, then five minutes of photo mode | the weather stays until you leave the photo mode | |
| S1 | Open and close the window with F2 ten times, also with very short taps, and once while running | it reacts every time | `wtu`: "problems" |
| S2 | In the window, let the mouse rest on a button for five seconds, then click it; rest again, then move quickly to another one and click | both act at once | how long it took, on which page |
| S3 | `wtu` after half an hour of play | the line "cost": about 1 ms of each second or less, worst frame below 5 ms | send the line |
| S4 | A boss fight or mission with weather of its own while you hold a new weather | yours is back at the latest ten minutes after the fight, or on the next map | `wtu`: what stands behind "not shown by the game" |
| R1 | **Update from an older version:** note three settings, replace both files, start | everything as before; `wtu` says "settings taken over" at most once, at the first start | send the old `weather_time_ultra.json` |
| R2 | Replace only the mod, not the weather file | a short message at the start; Settings names it in yellow | |
| R3 | Noon, clear, then "Giant sun" | the sun travels down to the horizon within the seconds of the change, without jerks; huge disc behind the mountains; warm around it, blue above | is the way of the sun beautiful or disturbing? too fast? |
| R4 | Noon: Aurora, Ocean of stars, Solar eclipse, Thin air | northern lights and stars can be seen by day, the eclipse is dark with a bright ring; the ground is not black | too bright, too dark, or nothing to be seen: which one |
| R5 | Thunder fury for five minutes with running time | the rain swells and calms down, the sound with it, once in about three minutes | whether one notices it at all |
| R6 | Vaporwave, Red giant, Golden hour, Western, Blood moon, Neon rain, one after another | each has two colours, a light side and a shade; none looks like a coloured filter | name + what is wrong |
| R7 | One of them, then "The game decides". Also Noir, and five seconds later Rain | after a minute everything is as before: sun high, edges of figures white, clouds white; look in the mountains above all | what stays |
| R8 | Fight at Red giant or Eclipse | enemies can be seen well | where not |
| E1 | Stories, "All off" in all four kinds, then switch on two stories that fit the time of day; quiet time 1 | only these two begin, by turns | which other one came |
| E2 | Switch a kind off, then click the dark field of one of its stories | a question with a third way "Only this story of its kind" | |
| E3 | `Viola_P` (Amara and the Vile Shadows) with the weather file: Rain, then Aurora, then a story | it rains, there are northern lights | whether nothing falls although the fog changes |
| E4 | Harmonica with the weather file: Aurora and Star ocean at night | northern lights, stars (before 0.15.0 they were missing there) | |
| E5 | `Banjo_P`: Heavy snow, then go into a house | it does not snow in the house | which house |
| E6 | The fight in the volcano with a chosen weather, second phase | the weather is there in both phases | `wtu` in the second phase |
| E7 | A mission or fight that sets the clock (Elpis), with own speed or without | sky and world change together, your weather is back within two seconds | what stays bright |
| N1 | Open the window | writing in the font of the game, in the language of the game, nothing cut off | a picture of the page |
| N2 | Change the language of the game in Steam or the menu, open the window again | the window speaks it too | which language |
| N3 | Point at ten buttons on different pages | the column on the right explains each | |
| N4 | Time, "Leave out: The night". Then "Night" | a question; "Do it and change that" makes it night, Escape changes nothing | |
| N8 | With a question on the screen, click on a tile that shines through beside it | nothing happens, also not after you have answered | which tile |
| N9 | "Leave out: The night", then hold Forward from noon until 22:00 and let go | the clock waits there and the window asks | |
| N5 | Settings: language Japanese, then Thai, then back | all characters are there, no boxes | which ones are boxes |
| N6 | A combination, then "The game decides" | after a minute every region has its own weather again | which region does not |
| N7 | New weathers of the four groups, two or three each | they look like their name and description | name + what is wrong |
| 0 | Load into the open world | a short message names the key F2; `wtu` in the console says "no problems so far" | send the lines with `[wtu]` |
| 1 | Press F2 | window opens, a quick click works, F2 and Escape close it **without** opening the pause menu, the character moves again | note what stays blocked; switching the mod off gives everything back |
| 2 | Time, Midnight, then "Freeze time". Wait 5 minutes | stays midnight | log |
| 3 | Clock frozen: Weather, Heavy rain | rain fades in within about 20 seconds, without a jump | the nudge does not draw: note whether it comes at all |
| 4 | Pull the sun along the time bar, forward and rewind buttons, then Own speed, Day 30x | sun moves smoothly, weather stays | note jerks |
| 5 | All purple tiles, one after the other | each looks like its name | note name + what is wrong: too bright, too dark, nothing falls |
| 6 | Noir, then Heavy rain. Volcanic ash, then world logic off, Snow | colours come back, snow is white again | the neutral layer is not enough |
| 7 | Combination "Frozen desert", then "The game decides" | whole world changes and comes back | note regions that stay |
| 8 | Stories: tell three of them | changes feel natural | names of those that do not |
| 9 | Quit while frozen with a weather, start again | goes on | log |
| 10 | **Co-op, friend without any file:** freeze at night, play 30 minutes | friend still has night | the main point of this mod: note his time |
| 11 | Friend joins while time is frozen | he has the same time within seconds | |
| 12 | Golden rain | friend sees rain, you see golden rain | |
| 13 | Friend with the weather file | sees golden rain | |
| 14 | Go to different regions, both frozen | each one's sky fades normally | |
| 15 | Switch the mod off | both clocks run again, weather goes back | |
| 16 | Arrow keys right after opening, and again after a click with the mouse. Then the controller: choose a button in the mod menu, open the window, D-pad and A | every tile can be reached and pressed | |
| 17 | Switch to another program and back while the window is open | mouse and buttons still work | |
| 18 | A DLC map, world logic off, Rain | rain | note the map |
| 19 | Note the clock, quit, start again | the clock goes on within two minutes of where it stood | `wtu`, note the time shown |
| 20 | Lottery, "One after another", three weathers with one ticket each, 1 minute | they come one after another | |
| 21 | Crystal air at noon, Bright night at midnight | far view without grey; night in which you can see | too bright or too dark |
| 23 | Open the window, change through all tabs, click quickly on ten weathers | no stutter; the first visit to a tab takes a blink, the second nothing; no old tile is left over | note the tab, `wtu` |
| 24 | Window open, start a story, go to the page Weather | the lit tile follows the story without a click | |
| 25 | Play for ten minutes, then `wtu` | "cost": about 1 ms of each second, longest frame about 5 ms | send the line |
| 26 | Frozen clock, watch a long shadow while a weather changes | the shadow stands, the light changes | with friends: the same on their side |
| 22 | **Last of all:** Settings, "Remove the mod", twice | message; the sky goes back; `sdk_mods` holds neither `weather_time_ultra.sdkmod` nor `settings/weather_time_ultra.json`; after closing the game the `.pak` can be deleted | note which file is still there |
