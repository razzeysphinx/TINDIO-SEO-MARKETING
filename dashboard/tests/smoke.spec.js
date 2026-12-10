const {test,expect}=require('@playwright/test');
test('dashboard navigation and submission controls',async({page})=>{
 await page.goto('http://127.0.0.1:3000');
 await expect(page.getByRole('heading',{name:'TINDIO Marketing OS'})).toBeVisible();
 await page.getByRole('link',{name:'Jobs',exact:true}).click();
 await expect(page.getByRole('button',{name:'Submit job'})).toBeVisible();
 await expect(page.getByRole('link',{name:'Approvals',exact:true})).toBeVisible();
});
