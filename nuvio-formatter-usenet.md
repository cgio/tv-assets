# Native Nuvio Formatter

Here is my handmade (non-LLM) formatter specifically designed for Nuvio-native ("built-in") Usenet.

![alt-text](nuvio-formatter-usenet-screen-1.webp)

Enjoy! 🎈🦓 🍹


### Install
1. Nuvio -> Settings -> Integrations -> Connected Services -> Usenet -> Search Results -> Scroll all the way down and enable "Use Debrid Formatting"
2. Nuvio -> Settings -> Integrations -> Connected Services -> Web Editor
3. Using your device, scan the displayed QR code
4. Paste the Name and Description templates (see below) -> Save Settings -> (green success text should appear)
5. Navigate back to Home, Library, etc. -> load a show or movie to test the new formatter style

Providing your provider(s) and indexer(s) are configured, your "Built-in Usenet" results will be formatted/styled accordingly.


## Name Template
```
{stream.size::>0::or::stream.bitrate::exists::or::stream.duration::exists::or::stream.quality::exists::or::stream.indexer::exists::or::stream.releaseGroup::exists["▶️ "||""]}{stream.size::>0["{stream.size::bytes}"||""]}{stream.size::>0::and::stream.bitrate::exists[" • "||""]}{stream.bitrate::exists["{stream.bitrate}"||""]}{stream.size::>0::or::stream.bitrate::exists["{stream.duration::exists[' • '||'']}"||""]}{stream.duration::exists["{stream.duration}"||""]}{stream.size::>0::or::stream.bitrate::exists::or::stream.duration::exists["{stream.quality::exists[' • '||'']}"||""]}{stream.quality::exists["{stream.quality::upper::replace('BLURAY REMUX','REMUX')::replace('BLURAY','BLU-RAY')}"||""]}{stream.size::>0::or::stream.bitrate::exists::or::stream.duration::exists::or::stream.quality::exists["{stream.indexer::exists[' • '||'']}"||""]}{stream.indexer::exists["{stream.indexer}"||""]}{stream.size::>0::or::stream.bitrate::exists::or::stream.duration::exists::or::stream.quality::exists::or::stream.indexer::exists["{stream.releaseGroup::exists[' • '||'']}"||""]}{stream.releaseGroup::exists["{stream.releaseGroup}"||""]}
```

## Description Template
```
{stream.title::exists::or::stream.year::exists::or::stream.network::exists::or::stream.edition::exists["🍿 "||""]}{stream.title::exists["{stream.title::title}"||""]}{stream.title::exists::and::stream.year::exists[" "||""]}{stream.year::exists["({stream.year})"||""]}{stream.title::exists::or::stream.year::exists["{stream.network::exists[' • '||'']}"||""]}{stream.network::exists["{stream.network}"||""]}{stream.title::exists::or::stream.year::exists::or::stream.network::exists["{stream.edition::exists[' • '||'']}"||""]}{stream.edition::exists["{stream.edition}"||""]}
{stream.seasonEpisode::exists["🥤 {stream.seasonEpisode::join(' ')::replace('S0','S')::replace('E0', 'E')::replace("-0","-")::replace("0E","0 E")::replace("1E","1 E")::replace("2E","2 E")::replace("3E","3 E")::replace("4E","4 E")::replace("5E","5 E")::replace("6E","6 E")::replace("7E","7 E")::replace("8E","8 E")::replace("9E","9 E")
}"||""]}
{stream.resolution::exists::or::stream.encode::exists::or::stream.visualTags::exists["🎞️ "||""]}{stream.resolution::=2160p["4K UHD"||""]}{stream.resolution::=1440p["QHD"||""]}{stream.resolution::=1080p["FHD"||""]}{stream.resolution::=720p["HD"||""]}{stream.resolution::=576p::or::stream.resolution::=480p["SD"||""]}{stream.resolution::=360p::or::stream.resolution::=240p::or::stream.resolution::=144p["LD"||""]}{stream.resolution::~unk["?"||""]}{stream.resolution::exists::and::stream.encode::exists[" • "||""]}{stream.encode::exists["{stream.encode}"||""]}{stream.resolution::exists::or::stream.encode::exists["{stream.visualTags::exists[' • '||'']}"||""]}{stream.visualTags::exists["{stream.visualTags::join(' • ')}"||""]}
{stream.audioTags::exists::or::stream.audioChannels::exists["🔊 "||""]}{stream.audioTags::exists["{stream.audioTags::join(' • ')}"||""]}{stream.audioTags::exists::and::stream.audioChannels::exists[" • "||""]}{stream.audioChannels::exists["{stream.audioChannels::join(' • ')}"||""]}
{stream.languageEmojis::exists["💬 {stream.languageEmojis::title::replace('🇬🇧','🇺🇸')::join(' • ')}"||""]}
```


### Recommendations

- If necessary, apply the setting to sort by file size.
- Apply the setting to allow Usenet results to appear as they arrive vs. all at once: "Show results as each indexer answers"
- On a 1 Gb fiber connection, TorBox's new NNTP never needed > 20 connections using a heavily debloated Fire Stick 4K Max (2nd Gen). Using this metric, set the # of connections per provider accordingly as 20 connections should sufficiently saturate the capabilities of common Android TV WiFi hardware. Therefore, 20 connections per 1 Gb is recommended unless the Android TV device's WiFi capabilities are better. Nuvio's Tune Connections feature confirmed 20 connections are ideal.


### Concept

Usenet has more higher-fidelity files (remuxes, isos, etc.) than debrid.

- Higher fidelity = greater immersion and joy
- Higher fidelity = larger file size/bitrate

...That's why file size and bitrate are priority/top items in the formatter.

The entire layout is minimal, logical, and matches Nuvio's existing design; e.g., "S1 E1" vs. "S01E01", "BLU-RAY" vs. "Bluray", etc. 


### Notes:
- Nuivio's formatter and native usenet are limited and in early, active development. Nuvio uses a light implementation of the AIOStream's formatter. 
- Corrects "Bluray" to "BLU-RAY" and "Blu-ray Remux" to simply, "REMUX".
- Corrects "dual" to "Dual" ("Multi" string handling is already correct in Nuvio's repo) and forces titlecase on release title.
- Nuvio bug: the string used for `::join()` is ignored for country flags and instead, a comma is used.


---
[![Video Title](https://img.youtube.com/vi/VkCdgiSUO_8/0.jpg)](https://www.youtube.com/watch?v=VkCdgiSUO_8)
