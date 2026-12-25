import unittest
from reviews import REPO, OWNER, review, revision

class ReviewTest(unittest.TestCase):
    def test_evidence(self):
        item=dict(key='introduction',title='Test',issue=2)
        cfg=dict(approved_reviewers=['peer'], comments={})
        self.assertIn("Awaiting",review(item,cfg))
        cfg['comments']['introduction']=1
        rec=dict(user=dict(type='User',login='peer'),id=1,updated_at='2026-01-01',
                 issue_url=f'https://api.github.com/repos/{REPO}/issues/2',html_url='example',
                 body='I approve the scientific content of introduction at '+revision(item)+'.')
        check=lambda:review(item,cfg,lambda _:rec)
        for login in ('peer',OWNER):
            rec['user']['login']=login
            self.assertIn("Human reviewed",check())
        from unittest.mock import patch
        from pathlib import Path
        with patch('reviews.dependencies',return_value=[Path("examples/oral/model.json")]):
            self.assertIn("Changed since",check())
        item['title']='Edited'
        self.assertIn("Changed since",check())
        rec['user']['login']='stranger'
        self.assertRaises(ValueError,check)
        rec['user']=dict(type='Bot',login=OWNER)
        self.assertRaises(ValueError,check)

if __name__=='__main__':
    unittest.main()
