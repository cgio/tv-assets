# Native Nuvio Formatter

Here is my handmade (non-LLM) formatter specifically designed for Nuvio-native ("built-in") Usenet.

Enjoy! 🎈🦓 🍹

### Install
1. Nuvio -> Settings -> Integrations -> Connected Services -> Web Editor
2. Using your device, scan the displayed QR code
3. Paste the Name and Description templates (see below) -> Save Settings -> (green success text should appear)
4. Navigate back to Home, Library, etc. -> load a show or movie to test the new formatter style

Providing your provider(s) and indexer(s) are configured, your "Built-in Usenet" results will be formatted/styled accordingly.

## Name Template
`{stream.size::>0::or::stream.bitrate::exists::or::stream.duration::exists::or::stream.quality::exists::or::stream.indexer::exists::or::stream.releaseGroup::exists["▶️ "||""]}{stream.size::>0["{stream.size::bytes}"||""]}{stream.size::>0::and::stream.bitrate::exists[" • "||""]}{stream.bitrate::exists["{stream.bitrate}"||""]}{stream.size::>0::or::stream.bitrate::exists["{stream.duration::exists[' • '||'']}"||""]}{stream.duration::exists["{stream.duration}"||""]}{stream.size::>0::or::stream.bitrate::exists::or::stream.duration::exists["{stream.quality::exists[' • '||'']}"||""]}{stream.quality::exists["{stream.quality::upper::replace('BLURAY REMUX','REMUX')::replace('BLURAY','BLU-RAY')}"||""]}{stream.size::>0::or::stream.bitrate::exists::or::stream.duration::exists::or::stream.quality::exists["{stream.indexer::exists[' • '||'']}"||""]}{stream.indexer::exists["{stream.indexer}"||""]}{stream.size::>0::or::stream.bitrate::exists::or::stream.duration::exists::or::stream.quality::exists::or::stream.indexer::exists["{stream.releaseGroup::exists[' • '||'']}"||""]}{stream.releaseGroup::exists["{stream.releaseGroup}"||""]}`

## Description Template
`{stream.title::exists::or::stream.year::exists::or::stream.network::exists::or::stream.edition::exists["🍿 "||""]}{stream.title::exists["{stream.title::title}"||""]}{stream.title::exists::and::stream.year::exists[" "||""]}{stream.year::exists["({stream.year})"||""]}{stream.title::exists::or::stream.year::exists["{stream.network::exists[' • '||'']}"||""]}{stream.network::exists["{stream.network}"||""]}{stream.title::exists::or::stream.year::exists::or::stream.network::exists["{stream.edition::exists[' • '||'']}"||""]}{stream.edition::exists["{stream.edition}"||""]}
{stream.seasonEpisode::exists["🥤 {stream.seasonEpisode::join(' ')::replace('S0','S')::replace('E0', 'E')::replace("-0","-")::replace("0E","0 E")::replace("1E","1 E")::replace("2E","2 E")::replace("3E","3 E")::replace("4E","4 E")::replace("5E","5 E")::replace("6E","6 E")::replace("7E","7 E")::replace("8E","8 E")::replace("9E","9 E")
}"||""]}
{stream.resolution::exists::or::stream.encode::exists::or::stream.visualTags::exists["🎞️ "||""]}{stream.resolution::=2160p["4K UHD"||""]}{stream.resolution::=1440p["QHD"||""]}{stream.resolution::=1080p["FHD"||""]}{stream.resolution::=720p["HD"||""]}{stream.resolution::=576p::or::stream.resolution::=480p["SD"||""]}{stream.resolution::=360p::or::stream.resolution::=240p::or::stream.resolution::=144p["LD"||""]}{stream.resolution::~unk["?"||""]}{stream.resolution::exists::and::stream.encode::exists[" • "||""]}{stream.encode::exists["{stream.encode}"||""]}{stream.resolution::exists::or::stream.encode::exists["{stream.visualTags::exists[' • '||'']}"||""]}{stream.visualTags::exists["{stream.visualTags::join(' • ')}"||""]}
{stream.audioTags::exists::or::stream.audioChannels::exists["🔊 "||""]}{stream.audioTags::exists["{stream.audioTags::join(' • ')}"||""]}{stream.audioTags::exists::and::stream.audioChannels::exists[" • "||""]}{stream.audioChannels::exists["{stream.audioChannels::join(' • ')}"||""]}
{stream.languageEmojis::exists["💬 {stream.languageEmojis::title::replace('🇬🇧','🇺🇸')::join(' • ')}"||""]}`

Notes:
- Nuvio's native Usenet is in early/active development. This formatter is therefore limited in what it can do.
- TODO


---
https://youtube.com/watch?v=VkCdgiSUO_8
