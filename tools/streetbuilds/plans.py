"""Hand-selected own-model designs. Names below resolve within that model's mod slots.
No cross-model body geometry, tyre resizing, handling patches or invincibility bits.
See docs/STREET-BUILDS-AUDIT.md for evidence and validation boundaries.
"""
# model, title, theme, rim, livery, splitter, skirt, wing, diffuser, hood, accent
DESIGNS = [
 ('cheetah2', 'Acid Cathedral', 'Retro-futurism', 'High-end Inset Classic Five Rims', 'Acid Trip', 'Retro Street Splitter', 'Flat Winged Skirts', 'Retro Race Wing', 'Retro Diffuser', 'Sport Hood', 'Pink'),
 ('emerus', 'Prism Shift', 'Optical art', 'Dinka SPL Rims', 'Artist Felipe Pantone', 'Competition Splitter', 'Dual Winged Skirts', None, 'Performance Diffuser', None, 'Blue'),
 ('furia', 'Grid Reaper', 'Circuit', '10s Race Sport Rims', 'BINJA Race Track Pro', 'Race Splitter', 'Dual Finned Skirts', 'Track Wing', 'Performance Diffuser', 'Race Hood', 'Red'),
 ('infernus2', 'Afterburner 96', 'Retro-futurism', 'Bolted 90s Telephone Rims', None, 'Retro Street Splitter', 'Extruded Skirts', 'Retro Race Wing', 'Adjustable Diffuser', 'Race Hood', 'Orange'),
 ('italirsx', 'Wasteland Royalty', 'Street art', 'TORQ Ruff Weld Mega Deeps', 'Wasteland Survivor', 'Performance Splitter', 'Aggressive Winged Skirts', 'Bunny Spoiler', 'Performance Diffuser', 'Vented Hood', 'Purple'),
 ('tempesta', 'Eaton Afterhours', 'Street art', 'Forgbilt Domed Turbofan Rims', 'Artist Tristan Eaton', 'Custom Splitter w/ Winglets', 'High Winged Skirts', 'Aggressive Top Mounted Wing', 'Performance Diffuser', 'Vented Hood', 'Pink'),
 ('thrax', 'Obsidian Crown', 'Sculpture', 'SOB Deep Multispokes', None, 'Curved Winged Splitter', 'Dual Finned Skirts', None, 'Performance Diffuser', 'Race Hood', 'Gold'),
 ('vitello', 'Civil Disobedience', 'Street art', 'Forgbilt Short Open Fives', 'Artist Cleon Peterson', 'Competition Splitter', 'Dual Finned Skirts', 'Track Wing', 'Performance Diffuser', 'Performance Hood', 'Red'),
 ('zorrusso', 'Ultraviolet Blade', 'Sculpture', 'Aero 10s Sport Rims', None, 'Aggressive Splitter w/ Bolt-on Fins', 'Dual Finned Skirts', 'Flat Wing', 'Performance Diffuser', 'Vented Hood', 'Purple'),
 ('banshee', 'Hotline 99', 'Retro-futurism', 'Sensei Turbofan Rims', 'JS Retro Racer', 'Street Splitter', 'Square Winged Skirts', 'GT Wing', 'Curved Diffuser', 'Street Hood', 'Red'),
 ('carbonizzare', 'Typoe Vice', 'Street art', 'Forgbilt Fractal Rims', 'Artist Typoe', 'Curved Winged Splitter', 'Curved Dual Winged Skirts', 'Competition Wing', 'Performance Diffuser', 'Vented Hood', 'Pink'),
 ('comet7', 'Dimension Runner', 'Optical art', 'SOB Deep Multispokes', 'Another Dimension', 'Thick Splitter', 'Dual Winged Skirts', 'Top Mounted Race Wing', 'Angular Diffuser', 'Vented Hood', 'Blue'),
 ('cometretro', 'Marble Riot', 'Street art', 'Sensei Rounded Fives', 'Artists PichiAvo', 'Curved Winged Splitter', 'Custom Skirts', 'Large Ducktail', 'Multi-part Adjustable Diffuser', 'Performance Hood', 'Gold'),
 ('coquette', 'Venom Circuit', 'Circuit', 'Open Casket 10s Sport Rims', None, 'Race Splitter', 'Ramp Winged Skirts', 'Aggressive Top Mounted Wing', 'Race Diffuser', 'Inset Hood', 'Green'),
 ('coquette4', 'Dazzle Protocol', 'Optical art', 'Split Spoke 10s Sport Rims', 'Dazzle Glitch', 'Race Splitter', 'Short Aggressive Skirts', 'Aggressive Top Mounted Wing', 'Race Diffuser', 'Race Hood', 'Blue'),
 ('growler', 'City Limit', 'Circuit', 'SOB Large Track Turbofan Rims', 'Citylets Race Track', 'Thick Splitter', 'Short Finned Skirts', 'Top Mounted Race Wing', 'Race Diffuser', 'Vented Hood', 'Orange'),
 ('neon', 'Ion Ghost', 'Sculpture', 'Forged Pincer 10s Sport Rims', None, 'Street Splitter', 'Short Winged Skirts', 'Large Ducktail', 'Flat Street Diffuser', 'Ridged Hood', 'Blue'),
 ('schafter3', 'Executive Riot', 'Sculpture', 'Forgbilt Flat Classic Sixes', None, 'Splitter w/ Bolted Winglets', 'Race Skirts', 'Lipped Wing', 'Flat Diffuser', 'Vented Hood', 'Purple'),
 ('sentinelclassic2', 'Cassette Club', 'Retro-futurism', 'Deep Dish Snowflakes', None, 'Retro Street Splitter', 'Two Tier Winged Skirts', 'Flat Adjustable Wing', 'Custom Diffuser', 'Raised Hood', 'Orange'),
 ('sultan', 'Storm Chaser', 'Optical art', 'K.G Speed Turbofan Rims', 'Neon Storm', 'Competition Splitter', 'Flat Winged Skirts', 'Tall Flat Wing', 'Multi-part Adjustable Diffuser', 'Performance Hood', 'Pink'),
]
NOTES = [
 'The low wedge gets an acid livery, inset five-spoke wheels and a period race wing. Pink metal accents echo the graphic rather than competing with it.',
 'Pantone’s optical artwork follows the folded body. Dinka SPL wheels and a paired splitter/diffuser keep its existing rear aero silhouette intact.',
 'A full circuit silhouette: BINJA graphics, an open multispoke wheel and a matched race nose, finned sill and track wing.',
 'The long, flat 1990s body gets bolted telephone wheels and a period wing. Orange metal accents suggest afterburner heat over carbon surfaces.',
 'Wasteland graphics meet a sculpted bunny spoiler and deep-dish wheels. Purple highlights carry the theme around the cabin and mirrors.',
 'Tristan Eaton’s mural is the centerpiece. Broad turbofan discs calm the busy body artwork; a high mounted wing completes the sharp silhouette.',
 'Keep the Thrax’s integrated rear form. A curved splitter and deep multispoke wheels frame gold hardware and dry carbon without grafting on a wing.',
 'Cleon Peterson’s artwork pairs with short open five-spoke wheels. Track aero and red hardware give the graphic a deliberate, uncompromising frame.',
 'The open cockpit remains the focus. Violet metal highlights, a low flat wing and finned aero trace its long taper without a roof transplant.',
 'Retro racing graphics follow the long hood. Sensei turbofan wheels and a GT wing keep the proportions coherent from nose to tail.',
 'Typoe artwork on the curved body, with Fractal wheels and a curved aero line. Pink accents tie the artwork to the hardware.',
 'Another Dimension graphics, deep multispoke wheels and a top mounted race wing turn the rounded coupe into an optical-art track build.',
 'Classical PichiAvo artwork meets rounded five-spoke wheels and a broad ducktail. Gold details complement the sculpture-inspired treatment.',
 'A low race splitter, ramped skirts and a top mounted wing define this sharp circuit build. Green calipers break up the carbon accents.',
 'Dazzle Glitch graphics wrap the angular D10. Split-spoke wheels, a race hood and matched race diffuser sharpen its geometric theme.',
 'Citylets race graphics, large turbofan wheels and compact finned skirts suit the smaller coupe. Orange accents punctuate the track silhouette.',
 'Forged pincer wheels and a large ducktail give the four-door a clean electric identity. Blue metal accents; KERS only, with no combustion turbo or exhaust added.',
 'An executive silhouette with a low lipped wing, flat six-spoke wheels and restrained violet hardware. Race skirts supply the visual edge.',
 'A boxy period build with deep-dish snowflakes, two-tier skirts and an adjustable wing. Orange accents and a raised hood recall cassette-era touring cars.',
 'Neon Storm graphics, turbofan wheels and a tall flat wing form a cohesive street-rally build. Pink details repeat the livery’s night-run attitude.',
]
