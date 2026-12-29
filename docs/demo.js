const DEMO = {
 "draft": "We are thrilled to announce that our team lunch has been rescheduled! Due to unforeseen maintenance at the venue, the event will now take place on Thursday, March 12 instead of Tuesday, March 10. Our new location, Lakeside Cafe, offers a vibrant atmosphere that fosters meaningful connection. Please ensure that you share your dietary preferences with Priya by Friday. We can't wait to see you there!",
 "people": [
  {
   "label": "Texts in a hurry",
   "samples": [
    "hey so the plumber came by, says the pipe under the sink is fine its just the washer. he'll be back tmrw around 11 w the part. can someone be home? i have a thing till 12 sorry",
    "ok update on the trip, trains are full on the 14th so i got us the 7:40 bus instead. its like 2 hrs longer but way cheaper lol. bring snacks bc last time there was nothing open at the stop",
    "movie is at 8 not 8:30, i read it wrong my bad. im getting there a bit early to grab seats so just text me when ur outside and ill come find u. also its freezing in there bring a jacket",
    "so the landlord finally replied, rent stays the same till june and then its going up 40. not amazing but honestly expected worse. he wants the signed thing back by sunday so pls dont forget like last time",
    "found ur charger, it was behind the couch the whole time. ill bring it thurs. also mom says hi and wants to know if ur coming for dinner, i said probably but u should prob tell her urself"
   ],
   "text": "hey so team lunch got moved, its thursday march 12 now not tuesday march 10, the venue has some maintenance thing going on. were doing it at lakeside cafe instead. pls tell priya ur dietary stuff by friday"
  },
  {
   "label": "Writes short and plain",
   "samples": [
    "Deploy moved to 16:00. The migration took longer than planned because the orders table has 40M rows and no index on created_at. Added the index, reran it, 12 minutes. Nobody needs to do anything. If you see timeouts before 16:00, that's why.",
    "Dropping support for the v1 export endpoint on 1 May. Two clients still call it: billing and the old dashboard. Billing is already patched. If you own the dashboard, change the URL and the date format. Docs are updated. Ask me if the dates look wrong.",
    "The flaky test was a real bug. Two workers could claim the same job when the clock ticked over between the read and the write. Fixed with a lock on the row. Ran it 500 times, no failures. Merging today unless someone objects.",
    "Laptop order is in. Five machines, 32 GB each, arriving the week of the 9th. Old ones go back to IT, wiped. Send me your asset tag before then. The number is on the sticker underneath, not the one in settings.",
    "Meeting notes. We keep Postgres. We don't add a queue yet, volume is about 300 jobs a day and cron handles it. Sam looks at the retry logic. Revisit in June or when jobs pass 5,000 a day, whichever comes first."
   ],
   "text": "Team lunch moved to Thursday, March 12, was Tuesday, March 10. The venue has unplanned maintenance. We're going to Lakeside Cafe instead. Tell Priya your dietary preferences by Friday."
  },
  {
   "label": "Warm and chatty",
   "samples": [
    "Hello my dears! Just a little note to say the garden came through the storm, all except the poor sweet peas, bless them. Do come on Sunday if you can, any time after two, and I'll have the kettle on. There's a lemon cake that needs eating!",
    "What a lovely evening that was! Thank you all for coming, and thank you to Martin for rescuing the potatoes. Somebody has left a rather nice green scarf on the banister, so do have a look and tell me if it's yours, and I'll pop it in the post.",
    "Well, we got there in the end! The boiler man came at last on Wednesday, terribly nice, and the house is warm again. So book club is back here after all, same time, seven o'clock. Do bring slippers, the hall floor is still like ice!",
    "Now then, the school fair. We made £312, which I think is rather marvellous considering the rain! A big thank you to everyone who baked. I still have four cake tins here with no names on, so please do come and claim them before I start using them myself.",
    "Just to let you know, my dears, that Gran is home and in very good spirits. She'd love visitors, but perhaps not all at once! Mornings are best, and do ring first. She has asked for grapes, and I'm told very firmly that they must be the seedless ones."
   ],
   "text": "Just to let you know, the team lunch has had to move, as there's some maintenance going on at the venue. It will now be on Thursday, March 12 instead of Tuesday, March 10, and we'll be at Lakeside Cafe. Do tell Priya by Friday what you can and can't eat!"
  }
 ]
};
