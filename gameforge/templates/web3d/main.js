// Entry of a gameforge web3d build: load data (design tables, strings), then hand over to the genre's game/boot.js.
import { start } from "./core/engine3d.js";
import game from "./game/boot.js";
start(game);
