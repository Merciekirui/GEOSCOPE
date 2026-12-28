"""Word-level context markers. A match never establishes a real supply event."""
import re
RULES={
'geopolitical':r'war|wars|conflicts?|military|missiles?|bomb\w*|drone\w*|sanction\w*|embargo\w*|attack\w*|strike\w*|tensions?|trade dispute\w*|tariffs?|crisis|crises|blockade\w*|protests?|unrest|violence|fighting|invasion|invad\w*|geopolitic\w*|ceasefire\w*|rebels?|ban|bans|banned|banning|terror\w*',
'threat_cue':r'threat\w*|risk\w*|warn\w*|fear\w*|could|may|might|concern\w*|tensions?|potential\w*|uncertain\w*',
'action_cue':r'attacked|struck|invaded|hit|bombed|seized|imposed|launched|halted|closed|sank|damaged|shut down|blocked|banned',
'supply_pressure':r'disrupt\w*|outage\w*|blockade\w*|shortage\w*|shut\w*|halts?|halted|embargo\w*|sanction\w*|(?:output|production|supply|export\w*) (?:cuts?|loss\w*|fall\w*|drop\w*|declin\w*)|cuts? (?:oil )?(?:output|production|supply|exports)|curb\w*',
'relief_cue':r'ceasefire\w*|truce\w*|resum\w*|reopen\w*|restor\w*|de.escalat\w*|lift\w* (?:the )?(?:ban|sanctions|blockade)|(?:output|production|supply|exports?) (?:increas\w*|ris\w*|recover\w*)',
'shipping':r'ship\w*|strait\w*|hormuz|red sea|suez|tankers?|marine|ports?|chokepoints?|pipelines?|freight|maritime',
'producer_policy':r'opec\w*|quota\w*|production|output|cuts? (?:supply|exports?)'}
PATTERNS={k:re.compile(r'\b(?:'+v+r')\b',re.I) for k,v in RULES.items()}
def markers(text):
    """Flag geopolitical and supply language using the documented text patterns."""
    flags={k:int(bool(pattern.search(text))) for k,pattern in PATTERNS.items()}
    flags['mixed_cue']=flags['supply_pressure']*flags['relief_cue']
    return flags
