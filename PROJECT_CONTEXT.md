# Word Play Archipelago - LLM Context & Developer Architecture Guide
> **Optimized for Gemini Flash 3.8 and Agentic AI Assistance**  
> This file contains the complete architectural specification, source code map, cross-system data flows, decompiled game references, and step-by-step developer recipes needed to modify, extend, or debug the **Word Play Archipelago** randomizer.

---

## 1. Project High-Level Overview

**Word Play Archipelago** is a complete multiworld randomizer implementation for the Steam rogue-lite word-building deckbuilder **Word Play** (built on Unity Mono, .NET Standard 2.1).

The repository consists of two integrated sub-projects:
1. **`ArchipelagoWorld/` (Python 3.8+ / Archipelago `apworld`)**:  
   The server-side world definition package. Defines all game options, item definitions, location definitions, difficulty logic rules, and slot data passed to the game client during handshake. Packaged as `word_play.apworld`.
2. **`ArchipelagoMod/` (C# / .NET Standard 2.1 / BepInEx 5.4.21+ / Harmony 2)**:  
   The client-side game mod. Patches into `Word Play` assembly (`Assembly-CSharp.dll`), connects to the Archipelago server over uncompressed WebSockets using `Archipelago.MultiClient.Net`, hooks game logic, injects custom UI, enforces restrictions, manages traps and unlocks, and syncs checks/items in real-time.

### Universal Portability & Public Distribution Principle
> [!IMPORTANT]
> **This mod is designed for general public use by anyone.**  
> It must run seamlessly out-of-the-box on any user's PC, Steam account, or OS configuration (Windows and Proton/Steam Deck).  
> **Key Portability Rules:**
> - **Zero Machine-Specific Hardcoding**: No hardcoded usernames, home directories (`C:\Users\...`), private IP addresses, fixed slot names, or Steam IDs in the source code or build configuration.
> - **Dynamic Engine Paths**: Mid-run saves always use `Application.persistentDataPath` (`ap_resumesavefile.json`), resolving dynamically to each player's local OS profile.
> - **Relative Asset Loading**: Mod assets (`Assets/`) are resolved relative to the mod's executing DLL location via `Path.GetDirectoryName(typeof(Plugin).Assembly.Location)`.
> - **Dynamic Multiworld Scoping**: Saves and item processing indices in `PlayerPrefs` are parameterized dynamically by `SeedName` and `SlotName` (`AP_LastItemIndex_{SeedName}_{SlotName}` and `AP_CompletedWins_{SeedName}_{SlotName}`), preventing collisions between different multiworld rooms or players.
> - **Config Neutrality**: Default configuration in `Plugin.cs` provides clean, generic defaults (`archipelago.gg`, `38281`, `Player1`, empty password).
> - **Build Environment Flexibility**: Project file `ArchipelagoMod.csproj` supports `WORDPLAY_DIR` and `WORDPLAY_MANAGED_DIR` environment variables to build against any custom Steam library path, falling back to standard default Steam directory.
>
> *(Note: The absolute paths under "Related File Locations" below represent the author's local development environment for AI agent context, but the codebase itself must remain 100% agnostic to them).*

### Related File Locations
- **Mod Source Repository**: `c:\Users\thugc\Desktop\Wordplay project\WordPlayArchipelago`
- **Decompiled Game Assembly**: `c:\Users\thugc\Desktop\Wordplay project\Decompiled` (Full decompiled `Assembly-CSharp` source)
- **Local Steam Game Directory**: `C:\Program Files (x86)\Steam\steamapps\common\Word Play`
- **Release Directory**: `c:\Users\thugc\Desktop\Wordplay project\WordPlayArchipelago\Release`

---

## 2. Repository & File Structure

```
WordPlayArchipelago/
├── package_release.py          # Automated build & package script for apworld & BepInEx zip bundle
├── BUILD.md                    # Build and packaging instructions
├── README.md                   # Player documentation, installation, and options reference
├── PROJECT_CONTEXT.md          # THIS FILE: Master context for AI / Gemini Flash 3.8
├── .gitignore
├── Release/                    # Distribution binaries (.apworld and mod .zip)
│   ├── word_play.apworld
│   └── WordPlayArchipelago_v1.0.0_with_BepInEx.zip
├── ArchipelagoWorld/           # Python World definition for Archipelago Core (0.6.0+)
│   ├── archipelago.json        # World metadata (game: "Word Play", world_version: "0.1.0")
│   ├── __init__.py             # WordPlayWorld class, itempool generator, slot_data builder
│   ├── Options.py              # YAML Options (Difficulty, WinsRequired, LockPerks, etc.)
│   ├── Items.py                # Item codes, classification, quantity, and tables
│   ├── Locations.py            # Location codes, difficulty scaling, round/shop/milestone logic
│   ├── Rules.py                # Logic rules (requirements for round access & milestones)
│   └── perk_tables.py          # Mappings for 118 modifiers, 27 upgrades, 18 gifts
└── ArchipelagoMod/             # C# Unity BepInEx Mod Source
    ├── ArchipelagoMod.csproj   # MSBuild project file (references Unity, BepInEx, MultiClient.Net)
    ├── nuget.config            # NuGet package source configuration
    ├── Plugin.cs               # BepInEx entrypoint, persistent Core GameObject, scene hooks
    ├── Assets/                 # Static assets (screamer audio .wav and GIF)
    │   ├── fnaf-meme-har-har.wav
    │   └── freddy.gif
    ├── Archipelago/            # Archipelago Core Client Logic
    │   ├── ArchipelagoClient.cs          # MultiClient.Net session, network loop, login, scouting
    │   ├── ArchipelagoGameController.cs  # In-game controller, per-frame updates, score monitors
    │   ├── ArchipelagoUI.cs              # IMGUI banners, active trap badges, LevelSelect poller
    │   ├── LocationManager.cs            # Dynamic shop check rotation, location ID calculations
    │   ├── ItemManager.cs                # Item effect dispatch, word length clamp, board slots
    │   ├── UnlockManager.cs              # Modifier/Upgrade/Gift unlock flags & placeholder slots
    │   ├── FillerManager.cs              # +5/+10 word points, +play, +refresh, gem injections
    │   ├── TrapsManager.cs               # Trap execution (bad slot, vowels 0, delete tile, screamer)
    │   ├── DeathLinkHandler.cs           # DeathLink outgoing/incoming packet bridge
    │   └── ScreamerManager.cs            # Fullscreen meme GIF/WAV popup player
    └── Patches/                # Harmony runtime patches for Word Play
        ├── TitleLevelSelectPatches.cs    # AP Mode button clone on title rack, config editor
        ├── RoundPatches.cs               # LogicManagerScript hooks (FinishRound, Start, GameOver, Complete)
        ├── ShopPatches.cs                # ShopManager & BonusStore hooks (AP checks, placeholders, reroll)
        ├── WordPatches.cs                # Word submission, milestones, single-word score hooks
        └── BoardTilePatches.cs           # Board tile cap (19 max glass limit) & uBonusTile slot tracking
```

---

## 3. ID Allocation & Protocol Tables

All IDs follow a deterministic, collision-free numeric schema based at **`91000`**.

### 3.1 Item IDs (`BaseItemId = 91000`)
| ID Range | Category | Items / Description |
|---|---|---|
| `91001` | Progression | **Progressive Word Length** (increases max letters allowed, default starts at 5, max 20) |
| `91002` | Progression | **Extra Board Slot** (unlocks permanent rack tile holder) |
| `91003` | Useful | **Extra Plays (+2)** (adds 2 plays/lives to current or pending run) |
| `91004` | Useful | **Extra Refreshes (+2)** (adds 2 shop/tile discards) |
| `91005` | Useful | **Golden Tile Pack** (+2 Golden tiles injected into bag) |
| `91006` | Useful | **Diamond Tile Pack** (+2 Diamond tiles injected into bag) |
| `91007` | Useful | **Emerald Tile Pack** (+2 Emerald tiles injected into bag) |
| `91008` | Useful | **Dot Tile Pack** (+2 Dot tiles injected into bag) |
| `91101` – `91106` | Filler | `+5 Word Score Bonus`, `+10 Word Score Bonus`, `+1 Play`, `+1 Refresh`, `+1 Gold Tile`, `+1 Diamond Tile` |
| `91201` – `91207` | Traps | `Lose Play Trap`, `Lose Refresh Trap`, `Delete Bag Letter Trap`, `Bad Letter Slot Trap`, `Vowels Zero Score Trap`, `Scramble Board Trap`, `Screamer Trap` |
| `92000` – `92117` | Perk Unlocks | **118 Game Modifiers** (mapped to BaseBonus game object names) |
| `93000` – `93026` | Perk Unlocks | **27 Tile Changes (Upgrades)** |
| `94000` – `94017` | Perk Unlocks | **18 Tile Additions (Gifts)** |

### 3.2 Location IDs (`BaseLocationId = 91000`)
| ID Range | Check Type | Formula / Description |
|---|---|---|
| `91001` – `91020` | Round Clears | `91000 + round` (Rounds 1 to 20, scaled by difficulty) |
| `91101` – `91157` | Shop Purchases | `91100 + ((round - 1) * 3) + cardIndex` (Round 1–19, 3 cards each) |
| `91201` – `91209` | Word Milestones | Single-word score reached: 30, 50, 80, 150, 300, 500, 650, 800, 1000 pts |
| `91301` – `91309` | Run Milestones | Cumulative run score reached: 250, 500, 1000, 1500, 2000, 3000, 4000, 5000, 7500 pts |

### 3.3 Difficulty Scaling Table
| Difficulty | Total Rounds | Word Score Milestones | Run Score Milestones | Total Checks |
|---|---|---|---|---|
| `easy` | 10 | 6 (up to 500 pts) | 6 (up to 3000 pts) | 49 checks (10 rds + 27 shop + 12 milestones) |
| `normal` / `hard` | 12 | 7 (up to 650 pts) | 7 (up to 4000 pts) | 61 checks (12 rds + 33 shop + 14 milestones) |
| `legendary` | 14 | 8 (up to 800 pts) | 8 (up to 5000 pts) | 71 checks (14 rds + 39 shop + 16 milestones) |
| `marathon` | 20 | 9 (up to 1000 pts) | 9 (up to 7500 pts) | 95 checks (20 rds + 57 shop + 18 milestones) |

---

## 4. Key Decompiled Game Architecture (`Word Play`)

The decompiled source in `c:\Users\thugc\Desktop\Wordplay project\Decompiled` reveals the core Unity structure of **Word Play**:

### 4.1 Essential Singletons & Classes
1. **`LogicManagerScript` (Core Game Controller)**
   - `Instance`: Singleton reference.
   - `currentRound` (int): Active round index (1-based).
   - `roundsToWin` (int): Number of rounds needed to complete the run. Set by AP mod to `TotalRoundsForDifficulty`.
   - `score` (int): Total cumulative score in the current run.
   - `vowelsDontScore` (bool): Base game flag used by the AP vowel trap.
   - `AddLives(int count)`: Awards extra plays to the player.
   - `ChangeNumberOfRefreshes(int count)`: Awards or removes shop/hand rerolls.
   - `FinishRound()`: Called when target score is achieved. Intercepted by `RoundFinishPatch`.
   - `GameOver(bool noTiles)`: Called when plays or tiles run out. Intercepted for DeathLink.
   - `GameComplete()`: Called when final round is cleared. Intercepted for AP run victory.

2. **`SubmissionScript` (Rack & Word Submission Area)**
   - `Instance`: Singleton.
   - `longestAllowedWord` (int): Maximum length of word that can be submitted. The AP mod controls this via `ItemManager.UnlockedWordLength`.
   - `tileHolderScripts` (List<TileHolderScript>): Submission rack boxes (up to 20 slots).
   - `submittingTiles` (List<TileScript>): Tiles currently positioned in the submission box.
   - `ElevenPlusShowing` (bool): Indicates if 11–20 letter submission row is visible.
   - `ShowAllSubmissionHolders()`: Expands submission holders beyond 10 letters.

3. **`SubmitWord` & `ScoreZoneScript` (Word Scoring)**
   - `SubmitWord.Instance`: Singleton.
   - `currentWordMultiplier`: Tracks active score multipliers for the current word. Mod adds filler buffs here.
   - `WordWasAccepted()`: Triggered when valid word is submitted.
   - `EndScreenStats.SubmittedWord(int wordScore, string currentWord)`: Intercepted by mod to check single-word score milestones and cumulative run score milestones.

4. **`ShopManager` & `BonusStore` (Draft / Card Shop)**
   - `ShopManager.Instance.BuyCard(int cardID)`: Intercepted by mod to check shop locations.
   - `BonusStore.Instance`: Controls which 3 cards are offered between rounds.
   - `BonusStore.Instance.PickThreeRandomUpgrades(bool reroll)`: Intercepted with prefix returning `false` to completely control shop drafting, support placeholder AP cards, and avoid locking the player out when perks are restricted.

5. **`LetterBagManager` & `SpecialTileManager` (Tile Deck & Bag)**
   - `LetterBagManager.Instance.AddExtraLetters(string tileCode, int count, bool showToaster)`: Injects tiles into the deck.
   - Tile code string structure: `"{Letter}{TypeID}0000"` (e.g. `"ES00000"` or `"AG00000"`).
   - `SpecialTileManager.Instance.GetTypeID(SpecialTileManager.TileTypes type)`: Returns internal type ID (`"S"` standard, `"G"` golden, `"D"` diamond, `"E"` emerald, `"F"` dot/fullstop).

6. **`ToolsScript` (Board Slots & Tools)**
   - `ToolsScript.Instance.permaSlots`: Number of permanent extra tile holders unlocked.
   - `ToolsScript.Instance.HowManyAvailableSlots()`: Remaining rack space.
   - `ToolsScript.Instance.AddBonusTile()`: Spawns an extra active tile rack slot.

7. **`LevelSelectScript` (Title Scene Mode Selector)**
   - Contains mode selection tiles (`pickerTiles`) on the title screen rack.
   - The mod clones the Casual mode tile (index 6, `'Q'`) to create an Archipelago (`'AP'`) tile under an `ARCHIPELAGO` header.

---

## 5. Mod Execution Model & Lifecycle

### 5.1 Scene Transitions & Persistence
1. **Scene `Title`**:
   - `Plugin.Awake()` creates `WordPlayArchipelago_Core` GameObject with `DontDestroyOnLoad`.
   - `StaticClient` (`ArchipelagoClient`) persists across all scene unloads.
   - `ArchipelagoClient.IsArchipelagoRun` is reset to `false`.
   - `TitleLevelSelectPatches` clones and attaches the `AP` button on the level select rack.
2. **Clicking `AP` Button**:
   - Reads BepInEx config (`ServerAddress`, `ServerPort`, `SlotName`, `Password`, `DeathLink`).
   - Connects WebSocket asynchronously to server.
   - Receives slot data and scouts all locations.
   - Updates title banner with connection state, difficulty, and wins progress.
3. **Scene `Game`**:
   - If `IsArchipelagoRun == true`, spawns `ArchipelagoGameController`.
   - Configures `LogicManagerScript.Instance.roundsToWin = TotalRoundsForDifficulty`.
   - Flushes pending items received while offline or in menus.
   - Enforces starting word length restrictions (`ItemManager.ApplyWordLengthRestriction()`).

### 5.2 Threading & Safe Network Queue
`Archipelago.MultiClient.Net` runs on background network threads. Calling Unity API methods (e.g. `GameObject`, `Transform`, `DOTween`, `PlayerPrefs`, `LogicManagerScript`) from network threads causes immediate crashes or silent failures.
- **Rule**: All callbacks from `session.Items.ItemReceived`, `session.Locations.ScoutLocationsAsync`, or `DeathLink` use:
  ```csharp
  ArchipelagoClient.EnqueueMainThreadAction(() => {
      // Safe Unity execution on main thread
  });
  ```
- `ArchipelagoClient.Update()` runs on `ArchipelagoRunner.Update()` and drains `_mainThreadQueue` every frame.

### 5.3 Silent Replay vs Real-Time Items & Deduplication
To ensure that reconnecting to an in-progress seed doesn't re-trigger traps, duplicate consumables, or spam banners:
- `LastProcessedItemIndex` is persisted in `PlayerPrefs` with key: `$"AP_LastItemIndex_{SeedName}_{SlotName}"`.
- `ArchipelagoClient` reads `session.Items.AllItemsReceived` directly using sequential 0-based indices `i = 0 .. AllItemsReceived.Count - 1`. (Note: `session.Items.Index` must NOT be used per-item because in `Archipelago.MultiClient.Net` it returns the total item count rather than the dequeued item's index).
- `_processedItemIndices` tracks each received item index, ensuring each unique index from the server is processed exactly once without false duplicates.
- When an item packet arrives:
  - If `itemIndex < LastProcessedItemIndex`: Run with `silentReplay: true`. Restores permanent stats (`UnlockedWordLength`, `ExtraBoardSlotsReceived`, `UnlockManager.RegisterUnlock`) without triggering banners, traps, or granting consumable plays.
  - If `itemIndex >= LastProcessedItemIndex`: Process as live item, advance `LastProcessedItemIndex`, save to `PlayerPrefs`, and show UI notifications.
- In `ItemManager`, `AppliedBoardSlots` tracks slots applied within the current scene instance, preventing double additions across round transitions or repeated callbacks while syncing with `ToolsScript.permaSlots`.

### 5.4 In-Progress Run Persistence & Save Isolation
Mid-run state is preserved cleanly across disconnects, crashes, and relaunches, while maintaining complete isolation between normal Word Play games and Archipelago runs:
- **Dedicated AP Save File**: Archipelago saves to a separate save file `ap_resumesavefile.json` in `Application.persistentDataPath` via `SaveDataSavePatch` and `SaveDataLoadPatch` using `ApSaveData` (derived from `SaveData.DataToSave`).
  - Serializes full game state along with active shop state: `shopIsShowing`, `shopPerkNames`, `shopLocationIds`, `placeholderSlots`, and `shopRerollCost`.
  - Preserves exact shop drafts across ALT+F4 and quits. When resuming into a state where `shopIsShowing` is true (or `score >= scoreToNext`), `ShopSaveManager` restores the exact perks and AP location checks, re-opens `ShopManager.Instance.ShowShop()`, and suppresses duplicate play rewards via `LogicManagerAddLivesPatch`.
  - New shop rolls use deterministic seeding (`gameSeed ^ (round * 10007)`) so even existing legacy saves generate deterministic choices on resume.
- **Vanilla Save File Integrity**: Normal game modes continue saving to `resumesavefile.json`. Archipelago runs never overwrite vanilla save files or touch `MetaGameRules.Instance.AcknowledgeInProgressGame` / `MetaGameRules.Instance.hasInProgressData`.
- **Main Menu Resume Button**:
  - The Main Menu Resume button remains 100% normal and only tracks and resumes normal vanilla games (e.g. `Casual, Round 3` or `Normal, Round 2`).
  - Clicking Resume on the Main Menu will never trigger Archipelago connection or launch an Archipelago run.
- **Archipelago Run & Resume in Difficulty Selection**:
  - All Archipelago runs are started or resumed exclusively within the Level Select (`AP` mode selector) screen.
  - If an in-progress AP run exists (tracked via `ap_resumesavefile.json` and `AP_RunInProgress`), the AP panel presents two dedicated buttons: **`RESUME (ROUND X)`** (green button) and **`NEW RUN`** (warm amber button).
  - Clicking `Resume (Round X)` reconnects/launches AP and loads `ap_resumesavefile.json`.
  - Clicking `New Run` deletes `ap_resumesavefile.json`, clears `AP_RunInProgress`, and launches a fresh AP run without affecting any saved normal game.
  - Selecting any other difficulty tile (Easy, Normal, Hard, Legendary, Marathon, Casual, etc.) immediately hides all AP buttons and restores the standard vanilla `Play` button.
- In `LogicManagerStartPatch` and `ArchipelagoGameController`:
  - When `resumedGame == true`, `LocationManager.OnNewRun()` is bypassed so shop checks are not wiped.
  - `_completedRounds` is pre-populated up to `currentRound - 1` to prevent duplicate checks.

### 5.5 Victory Screen & Endless Mode Safety
- In vanilla, winning a run presents an `"Endless Mode"` button on `GameOverScreen`. In Archipelago mode:
  - The Win Screen button is dynamically patched to **`Next Run ({CompletedWins}/{WinsRequired})`** (or **`Play Again`** once the goal is reached).
  - Clicking this button executes `RestartGame()` to cleanly launch the next run toward the goal.
- If Endless mode is ever entered or rounds exceed `TotalRoundsForDifficulty`:
  - `LogicManagerScript.IsSpecialRound` clamps `specialRoundWeAreOn` to prevent `ArgumentOutOfRangeException`.
  - `RoundFinishPatch`, `ArchipelagoGameController`, and `ShopCardBuyPatch` guard against sending non-existent checks beyond the configured difficulty.


---

## 6. How-To Developer Recipes

Use these recipes when making additions or modifications to the randomizer.

---

### Recipe 1: Adding a New Archipelago Item

#### Step 1: Update Python World (`ArchipelagoWorld/`)
1. In `ArchipelagoWorld/Items.py`:
   - Pick an unused ID (e.g. `BASE_ITEM_ID + 9` for useful/progression, `BASE_ITEM_ID + 107` for filler, or `BASE_ITEM_ID + 208` for trap).
   - Add to `item_data_table`:
     ```python
     "Super Wildcard Pack": ItemData(BASE_ITEM_ID + 9, ItemClassification.useful, 2),
     ```
   - If filler or trap, append the name to `filler_items` or `trap_items` list.
2. In `ArchipelagoWorld/__init__.py`:
   - If it has fixed quantity, `create_items()` automatically includes it from `item_data_table`.

#### Step 2: Update C# Mod (`ArchipelagoMod/`)
1. In `ArchipelagoMod/Archipelago/ItemManager.cs`:
   - Add a case inside `HandleReceivedItem(long itemId, string itemName, bool silentReplay)`:
     ```csharp
     case BaseItemId + 9: // Super Wildcard Pack
         if (!silentReplay)
         {
             InjectWildcardTiles(2);
             Plugin.Instance.UI.ShowBanner("+2 Wildcards Added to Bag!", Color.cyan, 4f);
         }
         break;
     ```
2. Implement your effect method using decompiled APIs (e.g. `LetterBagManager.Instance.AddExtraLetters(...)`).

---

### Recipe 2: Adding a New Location Check

#### Step 1: Update Python World (`ArchipelagoWorld/`)
1. In `ArchipelagoWorld/Locations.py`:
   - Assign an ID in the appropriate range.
   - Add the definition to `all_location_data_table`:
     ```python
     all_location_data_table["High Roller: 2000 Pts in Round 1"] = LocationData(BASE_LOCATION_ID + 401)
     ```
   - In `get_locations_for_difficulty(difficulty_name)`, add the location to `active_locations` if active for that mode.
2. In `ArchipelagoWorld/Rules.py`:
   - Set accessibility rule for the location if applicable:
     ```python
     set_location_rule("High Roller: 2000 Pts in Round 1", lambda state: state.has("Progressive Word Length", player, 3))
     ```

#### Step 2: Update C# Mod (`ArchipelagoMod/`)
1. In `ArchipelagoMod/Archipelago/LocationManager.cs`:
   - Add constant or helper method returning `BaseLocationId + 401`.
   - Update `GetLocationName(long locationId)` and `GetAllLocationIds()`.
2. Hook the trigger in the appropriate patch:
   - For round checks: `RoundPatches.cs`
   - For shop checks: `ShopPatches.cs`
   - For word checks: `WordPatches.cs`
   - Execute check:
     ```csharp
     Plugin.Instance.Client.CheckLocation(locationId, "High Roller Achievement!");
     ```

---

### Recipe 3: Adding or Modifying a Trap

#### Step 1: Update Python World
1. In `ArchipelagoWorld/Items.py`:
   - Add to `item_data_table`:
     ```python
     "Shuffle Hand Trap": ItemData(BASE_ITEM_ID + 208, ItemClassification.trap, 0),
     ```
   - Add `"Shuffle Hand Trap"` to `trap_items`.

#### Step 2: Update C# Mod
1. In `ArchipelagoMod/Archipelago/TrapsManager.cs`:
   - Add enum member:
     ```csharp
     public enum TrapType { ..., ShuffleHand }
     ```
   - Implement handler inside `TriggerTrap(TrapType type)`:
     ```csharp
     case TrapType.ShuffleHand:
         if (ToolsScript.Instance != null && ToolsScript.Instance.shuffle != null)
         {
             ToolsScript.Instance.shuffle.UseTool();
             Plugin.Instance.UI.ShowBanner("TRAP: Hand Shuffled!", Color.red, 4f);
         }
         break;
     ```
2. In `ArchipelagoMod/Archipelago/ItemManager.cs`:
   - Add dispatch case:
     ```csharp
     case BaseItemId + 208:
         if (!silentReplay) TrapsManager.TriggerTrap(TrapsManager.TrapType.ShuffleHand);
         break;
     ```

---

### Recipe 4: Writing a New Harmony Patch

When hooking into any decompiled class in `c:\Users\thugc\Desktop\Wordplay project\Decompiled`:
1. Check the decompiled class and method declaration (e.g. `ShopManager.cs` -> `public void RerollCards()`).
2. Create a patch class in `ArchipelagoMod/Patches/`:
   ```csharp
   using HarmonyLib;
   using WordPlayArchipelago.Archipelago;

   namespace WordPlayArchipelago.Patches
   {
       [HarmonyPatch(typeof(ShopManager), nameof(ShopManager.RerollCards))]
       public static class ShopRerollPatch
       {
           [HarmonyPrefix]
           public static void Prefix(ShopManager __instance)
           {
               if (!ArchipelagoClient.IsArchipelagoRun) return;
               Plugin.Logger.LogInfo("[ShopRerollPatch] Reroll triggered.");
           }
       }
   }
   ```
3. Access private/serialized fields using Harmony `Traverse`:
   ```csharp
   int privateValue = Traverse.Create(__instance).Field("somePrivateField").GetValue<int>();
   Traverse.Create(__instance).Field("somePrivateField").SetValue(privateValue + 1);
   ```
4. Always wrap with condition `if (!ArchipelagoClient.IsArchipelagoRun) return;` so standard vanilla game modes are never altered.

---

## 7. Packaging, Release & Build Workflow

The project contains a standalone automation script `package_release.py` in the root folder.

### 7.1 Prerequisites
- **.NET SDK 6.0+** (accessible in terminal via `dotnet`)
- **Python 3.8+** (accessible via `python`)

### 7.2 Commands
```powershell
# From c:\Users\thugc\Desktop\Wordplay project\WordPlayArchipelago:

# 1. Package both word_play.apworld and the complete BepInEx mod zip:
python package_release.py

# 2. Package ONLY the .apworld:
python package_release.py --apworld

# 3. Compile mod and package ONLY the game zip:
python package_release.py --mod
```

### 7.3 What `package_release.py` Does
1. **APWorld Compilation**: Zips `ArchipelagoWorld/` into `Release/word_play.apworld`, placing `archipelago.json` at root and `.py` files inside the `word_play/` namespace folder.
2. **Mod Compilation**: Executes `dotnet build ArchipelagoMod/ArchipelagoMod.csproj -c Release`.
3. **BepInEx Bundle Assembly**: Downloads/extracts clean `BepInEx_win_x64_5.4.23.2.zip`, stages `WordPlayArchipelago.dll`, `Archipelago.MultiClient.Net.dll`, `Newtonsoft.Json.dll`, and `Assets/` into `BepInEx/plugins/WordPlayArchipelago/`, and outputs `Release/WordPlayArchipelago_v1.0.0_with_BepInEx.zip`.

---

## 8. Crucial Rules & Common Pitfalls

> [!WARNING]
> **1. WebSocket Compression (permessage-deflate) is Unsupported in Unity Mono**  
> `Archipelago.MultiClient.Net` runs on Unity Mono's .NET Standard 2.1 implementation. Do NOT attempt to enable WebSocket compression. Archipelago server natively supports uncompressed sessions.

> [!IMPORTANT]
> **2. Unity Main Thread Marshaling**  
> Never interact with Unity GameObjects, Transforms, CanvasGroups, DOTween, or UI from async network tasks. Always dispatch to `_mainThreadQueue` / `EnqueueMainThreadAction()`.

> [!IMPORTANT]
> **3. DOTween Killing Before Inactive States**  
> The base game animates submission boxes and cards using DOTween (`DG.Tweening`). Calling `holder.gameObject.SetActive(false)` while an active tween is playing causes console spam and visual artifacts. Always call:
> ```csharp
> DOTween.Kill(holder);
> holder.transform.DOKill();
> ```
> before deactivating or changing layout properties.

> [!NOTE]
> **4. Safe Shop Placeholder Pattern**  
> If perk locking (`lock_modifiers`, `lock_tile_changes`, `lock_tile_additions`) is enabled, the player may own or unlock fewer perks than the shop requires (3 items). Never leave slots empty or crash `ShopManager`. The mod automatically inserts placeholder AP cards so shop checks can still be purchased.

> [!TIP]
> **5. Consulting Decompiled Source**  
> If unsure about method arguments or field names, inspect `c:\Users\thugc\Desktop\Wordplay project\Decompiled\`. Every class in `Assembly-CSharp` is available with full signatures and inspector attributes.

> [!IMPORTANT]
> **6. Glass Limit of 19 Board Tiles**  
> Board tiles represent the letters physically present on the rack/board available to construct words (base is 16 on 4x4 grid; AP Extra Board Slot items can add up to 3 more, totaling 19). Modifiers such as `uBonusTile` or `uFirstRoundHasExtraTile` must never cause active board spaces to exceed 19. Both `ToolsScript.AddBonusTile`, `GridManagerScript.AddBonusTile`, and `uBonusTile` are clamped at `MaxBoardTiles = 19`.

> [!IMPORTANT]
> **7. Dynamic Shop Card Selection & Warning**  
> End-of-round shop cards are always kept enabled and selectable so players can collect Archipelago checks at any time without having to dismantle their builds. However, when the player's modifier inventory (6/6) or letter upgrade inventory (3/3) is full, the card dynamically displays a prominent warning in both the header (`[FULL 6/6]`) and description (`⚠️ MODIFIERS FULL (6/6): Board is full! You will get the AP Check, but not this modifier`). If the player sells a modifier from their inventory drawer while looking at the choices, `BonusInventory.OnModifierSell` calls `ShopManager.CheckIfCanBuyCards()`, dynamically clearing the warning so the player knows they will receive both the check and the modifier. Selecting a card with a full inventory safely collects the AP check and discards the overflow bonus with a banner toast confirmation.

> [!IMPORTANT]
> **8. Universal Mod Distribution & Zero Machine-Specific Hardcoding**  
> This mod is a public tool for the entire Archipelago community. Never hardcode personal paths, developer usernames (`thugc` or any other OS username), local Steam directories, fixed slot names, or private room details into the codebase or packaged artifacts. All runtime file access must use Unity engine APIs (`Application.persistentDataPath`, `Assembly.Location`), and build paths must support standard environment overrides (`WORDPLAY_DIR`, `WORDPLAY_MANAGED_DIR`).
