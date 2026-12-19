const greetings = require("../resources/greetings.json");
const settings = require("../resources/settings.json");
console.log(greetings[settings.locale]);
