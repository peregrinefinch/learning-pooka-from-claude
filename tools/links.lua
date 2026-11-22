-- Rewrites links between chapters for the PDFs.
-- Whole book (metadata whole-book=true): "06-Actors.md" -> "#06-actors".
-- Single chapter: "06-Actors.md" -> the chapter on GitHub.
local repo = "https://github.com/peregrinefinch/learning-pooka-from-claude/blob/main/md/"
local whole = false

function Meta(meta)
  whole = meta["whole-book"] == true
end

function Link(link)
  local stem = link.target:match("^(%d%d%-[%w%-]+)%.md$")
  if stem then
    if whole then
      link.target = "#" .. stem:lower()
    else
      link.target = repo .. stem .. ".md"
    end
  end
  return link
end

return { { Meta = Meta }, { Link = Link } }
