# Parser tool

class JobParser:
    def parse(self, job_description):
        return ParsedJob(job_description)

class ParsedJob:
    def __init__(self, text):
        self.text = text

    def relax(self):
        pass

    def to_dict(self):
        return {"skills": [], "locations": []}
